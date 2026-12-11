"""Benchmark preflight: is this machine in a fit state to time things? (macOS; prints n/a elsewhere.)

Checks power source and battery %, Low Power Mode, thermal / performance warnings, the top CPU users other than us,
free memory and swap. Every check returns plain text; parsing is split out so it can be unit-tested on fixed output.
"""

from __future__ import annotations

import os
import re
import subprocess

BUSY_PCT = 20.0  # another process above this %CPU will steal cores from the benchmark
MIN_FREE_PCT = 30  # memory_pressure's "free percentage" below this means the run may page
MAX_SWAP_MB = 4096


def _sh(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def parse_batt(out: str) -> tuple[str | None, int | None]:
    src = re.search(r"drawing from '([^']+)'", out)
    pct = re.search(r"(\d+)%", out)
    return (src.group(1) if src else None, int(pct.group(1)) if pct else None)


def parse_therm(out: str) -> list[str]:
    """Problems in `pmset -g therm` output: any nonzero warning level, or a CPU speed limit below 100."""
    bad = []
    for m in re.finditer(r"(thermal|performance) warning level set to (\d+)", out, re.I):
        if int(m.group(2)) != 0:
            bad.append(f"{m.group(1).lower()} warning level {m.group(2)}")
    for m in re.finditer(r"CPU_Speed_Limit\s*=\s*(\d+)", out):
        if int(m.group(1)) < 100:
            bad.append(f"CPU speed limited to {m.group(1)} %")
    return bad


def parse_pressure(out: str) -> int | None:
    """Latest macOS thermal-pressure level from thermalmonitord's "mTPL = N" log lines (0 nominal .. 4 critical).
    `pmset -g therm` does not report this level; it is what throttles the CPU before any warning is recorded."""
    levels = re.findall(r"mTPL = (\d)", out)
    return int(levels[-1]) if levels else None


def parse_ps(out: str, skip_pids: set[int], n: int = 5) -> list[tuple[float, int, str]]:
    rows = []
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3:
            try:
                pct, pid = float(parts[0]), int(parts[1])
            except ValueError:
                continue
            if pid not in skip_pids:
                rows.append((pct, pid, os.path.basename(parts[2].strip())))
    return sorted(rows, reverse=True)[:n]


def parse_free_pct(out: str) -> int | None:
    m = re.search(r"free percentage:\s*(\d+)%", out)
    return int(m.group(1)) if m else None


def parse_swap_used_mb(out: str) -> float | None:
    m = re.search(r"used\s*=\s*([\d.]+)M", out)
    return float(m.group(1)) if m else None


def check() -> tuple[list[str], list[str]]:
    """(report lines, warnings). Empty warnings = looks clean."""
    lines, warn = [], []
    src, pct = parse_batt(_sh("pmset", "-g", "batt"))
    lines.append(f"power:        {src or 'n/a'} · battery {pct if pct is not None else 'n/a'} %")
    if src != "AC Power":
        warn.append(
            f"not on AC power ({src or 'unknown'}): laptops throttle on battery; results won't compare with AC runs"
        )
    lpm = re.search(r"lowpowermode\s+(\d)", _sh("pmset", "-g"))
    if lpm and lpm.group(1) == "1":
        warn.append("Low Power Mode is on")
    therm = parse_therm(_sh("pmset", "-g", "therm"))
    lines.append(f"thermal:      {'; '.join(therm) if therm else 'no thermal or performance warning recorded'}")
    warn += [f"thermal: {t}" for t in therm]
    tp = parse_pressure(
        _sh(
            "/usr/bin/log",
            "show",
            "--last",
            "1h",
            "--style",
            "compact",
            "--predicate",
            'process == "thermalmonitord" AND eventMessage BEGINSWITH "mTPL"',
        )
    )
    lines.append(
        "thermal pressure: "
        + (str(tp) if tp is not None else "no level change logged in the last hour (most likely nominal)")
    )
    if tp:
        warn.append(f"thermal pressure level {tp} (0 = nominal): the CPU may be throttled; let the machine cool")
    skip = {os.getpid(), os.getppid()}
    top = parse_ps(_sh("ps", "-Ao", "pcpu=,pid=,comm=", "-r"), skip)
    lines.append("top CPU:      " + ", ".join(f"{name} ({pid}) {p:.0f} %" for p, pid, name in top))
    warn += [f"{name} (pid {pid}) is using {p:.0f} % CPU" for p, pid, name in top if p > BUSY_PCT]
    free = parse_free_pct(_sh("memory_pressure", "-Q"))
    swap = parse_swap_used_mb(_sh("sysctl", "-n", "vm.swapusage"))
    lines.append(
        f"memory:       {free if free is not None else 'n/a'} % free · swap used "
        f"{swap if swap is not None else 'n/a'} MB"
    )
    if free is not None and free < MIN_FREE_PCT:
        warn.append(f"only {free} % memory free (want ≥ {MIN_FREE_PCT} %)")
    if swap is not None and swap > MAX_SWAP_MB:
        warn.append(f"{swap:.0f} MB of swap in use (want ≤ {MAX_SWAP_MB} MB)")
    return lines, warn


def require_ac(src: str | None = None, ask=input, out=print) -> bool:
    """Stall-hunting and speedup numbers are only comparable on AC power. Off AC, print a loud warning and continue
    only if the user types exactly "yes" (EOF, e.g. no terminal, counts as no)."""
    if src is None:
        src = parse_batt(_sh("pmset", "-g", "batt"))[0]
    if src == "AC Power":
        return True
    out(
        "\n".join(
            [
                "",
                "!" * 72,
                f"!!! NOT ON AC POWER (power source: {src or 'unknown'})",
                "!!! Every recorded stall happened on AC; on battery the machine is throttled differently, so",
                "!!! these timings won't compare with AC runs. Plug in and re-run unless this is deliberate.",
                "!" * 72,
            ]
        )
    )
    try:
        answer = ask('Type "yes" to continue anyway: ')
    except EOFError:
        answer = ""
    if answer.strip() != "yes":
        out("aborted: not on AC power")
        return False
    return True


def banner(lines: list[str], warn: list[str]) -> str:
    out = ["", "=" * 72, "BENCHMARK PREFLIGHT", "=" * 72, *lines]
    if warn:
        out += ["", "!" * 72, f"!!! {len(warn)} WARNING(S): this run's timings may not be quotable", "!" * 72]
        out += [f"!!!  - {w}" for w in warn]
        out += ["!" * 72]
    else:
        out += ["", "preflight: clean"]
    return "\n".join(out + ["=" * 72, ""])
