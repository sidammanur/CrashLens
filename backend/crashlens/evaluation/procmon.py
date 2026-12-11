"""Background-process monitor for benchmarks: what else was using the CPU, second by second, and was it there
when a run stalled?

`ProcMonitor` samples `ps` once a second (as a thread, or as a separate process via
`python -m crashlens.evaluation.procmon --pid <pid> --out <file>`). Each sample keeps the 10 processes that used
the most CPU *in that second*, from the change in each process's accumulated CPU time. ps's own %cpu is a decaying
average and would smear a short burst. The benchmark's own process tree is left out of the top 10 and summed
separately as "own". Each sample also records the Low Power Mode state.

After the run, `thermal_levels` reads macOS thermal-pressure changes ("mTPL = N" from thermalmonitord) from the
unified log (`pmset -g therm` doesn't report them). `attribute` then reports, for each stalled run, which known
background suspects were active, the thermal level and the Low Power Mode state. It also gives the same suspects'
activity in non-stalled runs, so "active during the stall" can be compared with how often they are active anyway.
One sample costs about 21 ms of CPU (`ps` + `pmset` spawns, measured on the M5).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import threading
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

TOP_N = 10
ACTIVE_PCT = 5.0  # a suspect counts as active in a second where it used at least this much of one core
# Known macOS background jobs that can take CPU, disk or memory bandwidth without being asked.
SUSPECTS = {
    "backupd": "Time Machine",
    "mds": "Spotlight",
    "mds_stores": "Spotlight",
    "mdworker": "Spotlight",
    "mdworker_shared": "Spotlight",
    "photoanalysisd": "Photos analysis",
    "mediaanalysisd": "media analysis",
    "softwareupdated": "Software Update",
    "cloudd": "iCloud",
    "bird": "iCloud",
}


# Committed summaries name background *system* processes but never the user's own apps: those are generalised to a
# category. Raw per-process samples are written to a separate, gitignored *_procs.json file.
APP_CATEGORIES = (
    (("browser", "chrome", "safari", "firefox", "brave", "arc", "edge", "opera", "webkit"), "browser"),
    (("pycharm", "jetbrains", "fsnotifier", "code helper", "cursor", "xcode", "sublime", "intellij", "vscode"), "IDE"),
    (("roblox", "steam", "minecraft", "epic games", "game"), "game"),
    (("claude", "chatgpt", "copilot"), "AI assistant"),
    (("slack", "discord", "zoom", "teams", "messages", "whatsapp", "telegram", "facetime"), "chat / calls"),
    (("spotify", "music", "tv", "vlc", "quicktime"), "media"),
    (("terminal", "iterm", "warp", "zsh", "bash", "sh", "fish", "tmux"), "terminal"),
)
SYSTEM_NAMES = {
    "WindowServer",
    "kernel_task",
    "launchd",
    "Python",
    "python",
    "python3",
    "node",
    "esbuild",
    "py-spy",
    "Finder",
    "Dock",
    "ControlCenter",
    "loginwindow",
    "Spotlight",
}


def generalize(name: str) -> str:
    """A process name that is safe to commit: named suspects and system daemons as-is, apps as a category."""
    if suspect(name) or name in SYSTEM_NAMES:
        return name
    low = name.lower()
    for keys, cat in APP_CATEGORIES:
        if any(low == k or low.startswith(k + " ") or (len(k) > 4 and k in low) for k in keys):
            return cat
    if (name.islower() and name.endswith("d")) or name.startswith("com.apple."):  # macOS daemons: launchd-style names
        return name
    return "other app"


def suspect(name: str) -> str | None:
    return SUSPECTS.get(name) or ("Spotlight" if name.startswith("mdworker") else None)


def parse_cputime(s: str) -> float:
    """ps TIME, e.g. '0:01.23', '227:14.33' (macOS: minutes uncapped) or '1-02:03:04' -> seconds."""
    days, _, rest = s.rpartition("-")
    sec = 0.0
    for part in rest.split(":"):
        sec = sec * 60 + float(part)
    return sec + (int(days) * 86400 if days else 0)


def parse_ps(out: str) -> dict[int, tuple[int, float, str]]:
    """`ps -Ao pid=,ppid=,time=,comm=` -> {pid: (ppid, cpu seconds, process name)}."""
    procs = {}
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            try:
                procs[int(parts[0])] = (int(parts[1]), parse_cputime(parts[2]), os.path.basename(parts[3].strip()))
            except ValueError:
                continue
    return procs


def top_delta(prev: dict, cur: dict, dt: float, own_roots: set[int], n: int = TOP_N) -> tuple[list, float]:
    """(top n other processes as [%cpu, pid, name] over the interval, %cpu of the own process tree)."""
    own_pids, frontier = set(own_roots), set(own_roots)
    while frontier:  # the benchmark and everything it spawned
        frontier = {p for p, (pp, _, _) in cur.items() if pp in frontier and p not in own_pids}
        own_pids |= frontier
    rows, own = [], 0.0
    for pid, (_, cpu, name) in cur.items():
        if pid in prev and prev[pid][2] == name:  # same pid and name: not a recycled pid
            pct = 100.0 * (cpu - prev[pid][1]) / dt
            if pid in own_pids:
                own += pct
            elif pct > 0:
                rows.append([round(pct, 1), pid, name])
    return sorted(rows, reverse=True)[:n], round(own, 1)


def parse_lpm(out: str) -> int | None:
    m = re.search(r"lowpowermode\s+(\d)", out)
    return int(m.group(1)) if m else None


def _sh(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _snapshot() -> dict:
    return parse_ps(_sh("ps", "-Ao", "pid=,ppid=,time=,comm="))


class ProcMonitor:
    def __init__(self, own_roots: set[int], period: float = 1.0) -> None:
        self.own_roots, self.period = set(own_roots), period
        self.samples: list[dict] = []  # {"t": epoch s, "lpm": 0/1/None, "own": %cpu, "top": [[%cpu, pid, name]]}
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._loop, daemon=True)

    def _loop(self) -> None:
        prev, t_prev = _snapshot(), time.time()
        while not self._stop.wait(self.period):
            cur, t = _snapshot(), time.time()
            top, own = top_delta(prev, cur, t - t_prev, self.own_roots)
            self.samples.append({"t": round(t, 2), "lpm": parse_lpm(_sh("pmset", "-g")), "own": own, "top": top})
            prev, t_prev = cur, t

    def start(self) -> ProcMonitor:
        self._th.start()
        return self

    def stop(self) -> list[dict]:
        self._stop.set()
        self._th.join()
        return self.samples


def parse_thermal_log(out: str) -> list[tuple[float, int]]:
    """`log show --style compact` thermalmonitord lines -> [(epoch s, mTPL level)], local time."""
    levels = []
    for m in re.finditer(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+) .*mTPL = (\d)", out, re.M):
        levels.append((datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S.%f").timestamp(), int(m.group(2))))
    return levels


def thermal_levels(t0: float, t1: float, lookback_s: float = 3600) -> list[tuple[float, int]]:
    """Thermal-pressure level changes from lookback_s before t0 to t1 (one `log show` query, a few seconds)."""
    fmt = "%Y-%m-%d %H:%M:%S"
    return parse_thermal_log(
        _sh(
            "/usr/bin/log",
            "show",
            "--style",
            "compact",
            "--start",
            datetime.fromtimestamp(t0 - lookback_s).strftime(fmt),
            "--end",
            datetime.fromtimestamp(t1 + 1).strftime(fmt),
            "--predicate",
            'process == "thermalmonitord" AND eventMessage BEGINSWITH "mTPL"',
        )
    )


def level_at(levels: list[tuple[float, int]], t: float) -> int | None:
    """Last logged level at or before t; None if no change was logged in the lookback (most likely nominal, 0)."""
    before = [lv for ts, lv in levels if ts <= t]
    return before[-1] if before else None


def _window(run: dict, samples: list[dict], levels: list[tuple[float, int]]) -> dict:
    # A sample at time t covers the second before it.
    win = [s for s in samples if run["t0"] < s["t"] <= run["t1"] + 1]
    active: dict[str, dict] = {}
    cpu_s: dict[str, float] = defaultdict(float)
    for s in win:
        for pct, _, name in s["top"]:
            cpu_s[generalize(name)] += pct / 100
            if suspect(name) and pct >= ACTIVE_PCT:
                a = active.setdefault(name, {"what": suspect(name), "max_pct": 0.0, "seconds_active": 0})
                a["max_pct"] = max(a["max_pct"], pct)
                a["seconds_active"] += 1
    lv = [level_at(levels, run["t0"]), *(x for ts, x in levels if run["t0"] < ts <= run["t1"])]
    known = [x for x in lv if x is not None]
    own = sorted(s["own"] for s in win)
    return {
        "suspects_active": active,
        "lpm": sorted({s["lpm"] for s in win if s["lpm"] is not None}),
        "thermal_at_start": lv[0],
        "thermal_max": max(known) if known else None,
        "top_other_cpu_s": [[n, round(v, 1)] for n, v in sorted(cpu_s.items(), key=lambda kv: -kv[1])[:5]],
        "own_cpu_pct_median": own[len(own) // 2] if own else None,
        "samples": len(win),
    }


def attribute(runs: list[dict], samples: list[dict], levels: list[tuple[float, int]]) -> dict:
    """runs: [{"label", "t0", "t1" (epoch s), "stalled"}]. Per stalled run: suspects, thermal, Low Power Mode."""
    stalled = [
        {**{k: r[k] for k in ("label", "t0", "t1")}, **_window(r, samples, levels)} for r in runs if r["stalled"]
    ]
    clean = [_window(r, samples, levels) for r in runs if not r["stalled"]]
    base: dict[str, int] = defaultdict(int)
    for w in clean:
        for name in w["suspects_active"]:
            base[name] += 1
    return {
        "active_pct": ACTIVE_PCT,
        "stalled_runs": stalled,
        "clean_runs": len(clean),
        "suspects_in_clean_runs": {n: f"{k}/{len(clean)}" for n, k in sorted(base.items())},
        "thermal_in_clean_runs_max": max(
            (w["thermal_max"] for w in clean if w["thermal_max"] is not None), default=None
        ),
    }


def _lvl(x: int | None) -> str:
    return "no change logged (likely 0)" if x is None else str(x)


def markdown(rep: dict) -> list[str]:
    md = [f"### Background activity at each stall (suspect = ≥ {rep['active_pct']:g} % of a core for ≥ 1 s)", ""]
    if not rep["stalled_runs"]:
        md.append("No stalled runs.")
    else:
        md += [
            "| Stalled run | Suspects active (max %, seconds) | Thermal level at start · max | Low Power Mode | "
            "Top other CPU users (CPU s) | Own CPU (median %) |",
            "|---|---|---|---|---|---|",
        ]
        for s in rep["stalled_runs"]:
            sus = (
                ", ".join(
                    f"{n} ({a['what']}: {a['max_pct']:g} %, {a['seconds_active']} s)"
                    for n, a in s["suspects_active"].items()
                )
                or "none"
            )
            lpm = {(): "n/a", (0,): "off", (1,): "ON"}.get(tuple(s["lpm"]), "changed during run")
            md.append(
                f"| {s['label']} | {sus} | {_lvl(s['thermal_at_start'])} · {_lvl(s['thermal_max'])} | {lpm} | "
                + ", ".join(f"{n} {v}" for n, v in s["top_other_cpu_s"])
                + f" | {s['own_cpu_pct_median']} |"
            )
    base = ", ".join(f"{n} {v}" for n, v in rep["suspects_in_clean_runs"].items()) or "none"
    md += [
        "",
        f"For comparison, suspects active in non-stalled runs: {base} (of {rep['clean_runs']} runs); "
        f"highest thermal level in non-stalled runs: {_lvl(rep['thermal_in_clean_runs_max'])}.",
        "",
    ]
    return md


def main() -> None:
    ap = argparse.ArgumentParser(description="sample other processes' CPU every second until --pid exits")
    ap.add_argument("--pid", type=int, required=True, help="the benchmarked process (excluded, with its children)")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    mon = ProcMonitor({a.pid, os.getpid()}).start()
    while True:
        try:
            os.kill(a.pid, 0)
        except ProcessLookupError:
            break
        time.sleep(1)
    a.out.write_text(json.dumps({"period_s": mon.period, "samples": mon.stop()}))


if __name__ == "__main__":
    main()
