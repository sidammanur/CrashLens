"""Reproduce and instrument the intermittent ~10 s reconstruction stall (docs/perf-notes.md, "Open finding").

Runs the baseline pipeline on the sample clips N times in ONE process (the setting where the stall reproduced) and
records, without changing pipeline code:

  * per-call wall time of the reconstruction functions and the OpenCV calls inside them (monkeypatched wrappers),
    so a pathological frame or call shows up as one outlier;
  * a 10 ms in-process stack sampler of the main thread, with process CPU time, page faults and context switches per
    sample (CPU flat during a stall = waiting; CPU climbing = computing);
  * every garbage-collector pause (gc.callbacks);
  * the PID, so scripts/stall_monitor.sh and `sudo py-spy dump/record` can attach.

  python scripts/diagnose_stall.py --runs 40 --out /tmp/stall_raw          # raw samples (large, not committed)
  python scripts/diagnose_stall.py --summarize /tmp/stall_raw.json ...      # results/stall_<sha>.{json,md}

While running, a run that exceeds 2x the median of the earlier runs of the same clip (--stall-s before there is one)
prints "STALL?" with the PID, so `sudo py-spy dump --pid <pid>` can be taken during it. The summary flags a run as a
stall if it took more than 2x the median of its clip, the same rule as bench-rr; with --procs it also reports
which background processes were active, the thermal-pressure level and Low Power Mode at each stall.
scripts/diagnose_stall.sh (make diagnose-stall) does all of this, plus `py-spy record --idle`.
py-spy needs root on macOS; the in-process sampler here is the no-sudo fallback.
"""

from __future__ import annotations

import argparse
import functools
import gc
import json
import os
import resource
import statistics
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))

CLIPS = ("left-turn", "red-light", "rear-end")
RECON_FUNCS = (
    "ego_from_video",
    "ego_window_features",
    "ego_step_features",
    "ego_step",
    "line_scan_speeds",
    "integrate_ego",
    "kalman_smooth",
    "measure_other",
    "signal_timeline",
    "snap_corners",
    "solve_camera",
)
STALL_FACTOR = 2.0  # same rule as scripts/bench.py
CV2_FUNCS = (
    "calcOpticalFlowPyrLK",
    "goodFeaturesToTrack",
    "findTransformECC",
    "resize",
    "cvtColor",
    "imread",
    "warpPerspective",
    "medianBlur",
)


class Recorder:
    def __init__(self) -> None:
        self.calls: list[dict] = []  # {run, fn, t0, dt}
        self.gc: list[dict] = []
        self.samples: list[dict] = []
        self.runs: list[dict] = []
        self.run = -1
        self.run_t0 = 0.0
        self.limit = 15.0  # live STALL? threshold for the current run (s)
        self._gc_t0 = 0.0
        self._stop = threading.Event()

    def wrap(self, mod, name: str, prefix: str) -> None:
        fn = getattr(mod, name, None)
        if fn is None:
            return

        @functools.wraps(fn)
        def w(*a, **k):
            t0 = time.perf_counter()
            try:
                return fn(*a, **k)
            finally:
                self.calls.append({"run": self.run, "fn": prefix + name, "t0": t0, "dt": time.perf_counter() - t0})

        setattr(mod, name, w)

    def on_gc(self, phase: str, info: dict) -> None:
        if phase == "start":
            self._gc_t0 = time.perf_counter()
        else:
            self.gc.append(
                {
                    "run": self.run,
                    "t0": self._gc_t0,
                    "dt": time.perf_counter() - self._gc_t0,
                    "gen": info.get("generation"),
                    "collected": info.get("collected"),
                }
            )

    def sampler(self, main_id: int, period: float = 0.01) -> None:
        flagged = -1
        me = threading.get_ident()
        while not self._stop.is_set():
            t = time.perf_counter()
            if self.run_t0 and t - self.run_t0 > self.limit and flagged != self.run:
                flagged = self.run
                print(f"STALL? run {self.run} has taken {t - self.run_t0:.0f} s (pid {os.getpid()})", flush=True)
            # The pipeline runs in a worker thread (TestClient -> anyio portal), not the main thread: keep every
            # thread that is inside CrashLens code, and record which thread it was.
            stacks = {}
            for tid, fr in sys._current_frames().items():
                if tid == me:
                    continue
                st = traceback.extract_stack(fr)
                if any("crashlens" in f.filename for f in st):
                    stacks[str(tid)] = [f"{Path(f.filename).name}:{f.lineno}:{f.name}" for f in st[-14:]]
            ru = resource.getrusage(resource.RUSAGE_SELF)
            self.samples.append(
                {
                    "t": t,
                    "run": self.run,
                    "cpu": ru.ru_utime + ru.ru_stime,
                    "majflt": ru.ru_majflt,
                    "minflt": ru.ru_minflt,
                    "nvcsw": ru.ru_nvcsw,
                    "nivcsw": ru.ru_nivcsw,
                    "threads": threading.active_count(),
                    "stacks": stacks,
                }
            )
            time.sleep(period)


def _summary_one(raw: dict) -> dict:
    import statistics as stats
    from collections import Counter, defaultdict

    runs, calls, samples = raw["runs"], raw["calls"], raw["samples"]
    rec = [r["stages"].get("reconstruct", 0) for r in runs]
    tot = [r["total_s"] for r in runs]
    med = stats.median(tot)
    clip_med = {c: stats.median(r["total_s"] for r in runs if r["clip"] == c) for c in {r["clip"] for r in runs}}
    for r in runs:  # same rule as bench-rr: more than STALL_FACTOR × the median of its clip
        r["stalled"] = r["total_s"] > STALL_FACTOR * clip_med[r["clip"]]
    stalls = [r for r in runs if r["stalled"]]
    per_fn = defaultdict(list)
    for c in calls:
        per_fn[c["fn"]].append(c["dt"])
    slowest = sorted(((max(v), fn, len(v), sum(v)) for fn, v in per_fn.items()), reverse=True)[:12]
    gaps = sorted((b["t"] - a["t"] for a, b in zip(samples, samples[1:])), reverse=True)[:5]
    first, last = (samples[0], samples[-1]) if samples else ({}, {})
    focus = max(runs, key=lambda r: r["stages"].get("reconstruct", 0))  # slowest reconstruction: where did it sit?
    in_focus = [
        st
        for s in samples
        if focus["t0"] <= s["t"] <= focus["t1"]
        for st in (s.get("stacks") or {"main": s.get("stack") or []}).values()
        if st
    ]
    leaf = Counter(" < ".join(reversed(st[-3:])) for st in in_focus).most_common(8)
    return {
        "command": raw.get("command"),
        "runs": len(runs),
        "clips": sorted(clip_med),
        "stall_rule": f"run > {STALL_FACTOR:g}x the median of its clip "
        f"({', '.join(f'{c} {m:.2f} s' for c, m in sorted(clip_med.items()))})",
        "total_s": {"min": round(min(tot), 2), "median": round(med, 2), "max": round(max(tot), 2)},
        "reconstruct_s": {
            "min": round(min(rec), 2),
            "median": round(stats.median(rec), 2),
            "max": round(max(rec), 2),
            "first": round(rec[0], 2),
            "last": round(rec[-1], 2),
        },
        "stalls": [
            {
                "run": r["run"],
                "clip": r["clip"],
                "total_s": round(r["total_s"], 2),
                "stages": {k: round(v, 2) for k, v in r["stages"].items()},
            }
            for r in stalls
        ],
        "slowest_single_calls": [
            {"fn": fn, "max_s": round(mx, 4), "calls": n, "sum_s": round(sm, 2)} for mx, fn, n, sm in slowest
        ],
        "gc": {
            "pauses": len(raw["gc"]),
            "max_s": round(max((g["dt"] for g in raw["gc"]), default=0), 4),
            "sum_s": round(sum(g["dt"] for g in raw["gc"]), 3),
        },
        "sampler": {
            "samples": len(samples),
            "largest_gaps_s": [round(g, 3) for g in gaps],
            "cpu_per_wall": round((last["cpu"] - first["cpu"]) / (last["t"] - first["t"]), 2) if samples else None,
            "major_faults_after_run0": (
                last.get("majflt", 0) - next((s["majflt"] for s in samples if s["run"] >= 1), 0)
            ),
            "involuntary_ctx_switches": last.get("nivcsw", 0) - first.get("nivcsw", 0),
        },
        "slowest_reconstruct_run": {
            "run": focus["run"],
            "clip": focus["clip"],
            "reconstruct_s": round(focus["stages"].get("reconstruct", 0), 2),
            "top_leaf_stacks": [{"stack": k, "samples": v} for k, v in leaf],
        },
    }


def _background(raw: dict, procs: Path) -> dict:
    from crashlens.evaluation import procmon

    samples = json.loads(procs.read_text())["samples"]
    runs = [
        {"label": f"run {r['run']} {r['clip']}", "t0": r["t0_wall"], "t1": r["t1_wall"], "stalled": r["stalled"]}
        for r in raw["runs"]
    ]
    levels = procmon.thermal_levels(runs[0]["t0"], runs[-1]["t1"]) if runs else []
    return procmon.attribute(runs, samples, levels)  # raw samples stay in the gitignored procmon file


def summarize(paths: list[Path], notes: list[str], procs: list[Path] | None = None) -> Path:
    from crashlens.evaluation import procmon, provenance

    header = provenance.header(" ".join(["python", "scripts/diagnose_stall.py", *sys.argv[1:]]))
    parts = []
    for i, p in enumerate(paths):
        raw = json.loads(p.read_text())
        part = {"raw_file": p.name, **_summary_one(raw)}  # _summary_one marks raw["runs"][k]["stalled"]
        if procs and i < len(procs):
            part["background"] = _background(raw, procs[i])
        parts.append(part)
    payload = {**header, "kind": "stall diagnosis", "notes": notes, "parts": parts}
    m = header["machine"]
    md = [
        "# Stall diagnosis",
        "",
        f"- git `{header['git_sha']}`{' (dirty tree)' if header.get('dirty') else ''} · {header['created_at']} · "
        f"`{header['command']}`",
        f"- machine: {m.get('chip')} ({m.get('cpu_cores_performance')}P+{m.get('cpu_cores_efficiency')}E CPU, "
        f"{m.get('ram_gb')} GB, "
        f"{m.get('power')}) · {m.get('os')}",
        *[f"- note: {n}" for n in notes],
        "",
    ]
    for x in parts:
        md += [
            f"## {x['raw_file']}: {x['runs']} runs in one process",
            "",
            f"`{x['command']}`",
            "",
            f"- total per run: {x['total_s']['min']}–{x['total_s']['max']} s (median {x['total_s']['median']})",
            f"- reconstruct per run: {x['reconstruct_s']['min']}–{x['reconstruct_s']['max']} s (median "
            f"{x['reconstruct_s']['median']}; first {x['reconstruct_s']['first']}, last {x['reconstruct_s']['last']})",
            f"- **stalls ({x['stall_rule']}): {len(x['stalls'])} of {x['runs']}**"
            + (f": {x['stalls']}" if x["stalls"] else ""),
            f"- GC: {x['gc']['pauses']} pauses, longest {x['gc']['max_s']} s, total {x['gc']['sum_s']} s",
            f"- sampler: {x['sampler']['samples']} samples at 10 ms; largest gaps {x['sampler']['largest_gaps_s']} s; "
            f"process CPU / wall {x['sampler']['cpu_per_wall']}; major page faults after run 0: "
            f"{x['sampler']['major_faults_after_run0']}",
            "",
            "| Slowest single call | max (s) | calls | total (s) |",
            "|---|---|---|---|",
            *[f"| `{c['fn']}` | {c['max_s']} | {c['calls']} | {c['sum_s']} |" for c in x["slowest_single_calls"]],
            "",
            f"Slowest reconstruction (run {x['slowest_reconstruct_run']['run']}, "
            f"{x['slowest_reconstruct_run']['clip']}, "
            f"{x['slowest_reconstruct_run']['reconstruct_s']} s), most frequent main-thread leaf stacks:",
            "",
            *[f"- {s['samples']} × `{s['stack']}`" for s in x["slowest_reconstruct_run"]["top_leaf_stacks"]],
            "",
        ]
        if "background" in x:
            md += procmon.markdown(x["background"])
    return provenance.write_results("stall", payload, "\n".join(md) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=15, help="pipeline runs in one process (clips rotate)")
    ap.add_argument("--out", help="raw output prefix (large; keep outside the repo)")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds to sleep before starting (to attach py-spy)")
    ap.add_argument(
        "--stall-s",
        type=float,
        default=15.0,
        help="live STALL? threshold until a clip has a completed run (then 2x that clip's median)",
    )
    ap.add_argument("--procs", nargs="+", type=Path, help="procmon .json per raw file (background CPU, Low Power Mode)")
    ap.add_argument("--summarize", nargs="+", type=Path, help="raw .json files -> results/stall_<sha>.{json,md}")
    ap.add_argument("--note", action="append", default=[], help="free-text condition notes for the summary")
    a = ap.parse_args()
    if a.summarize:
        print(f"wrote {summarize(a.summarize, a.note, a.procs)}")
        return
    if not a.out:
        ap.error("--out is required")

    rec = Recorder()
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CRASHLENS_DATA_DIR"] = tmp
        from crashlens import store

        store.DATA_DIR = Path(tmp)
        import cv2

        import eval_samples
        from crashlens.pipeline import reconstruct as R

        for n in RECON_FUNCS:
            rec.wrap(R, n, "R.")
        for n in CV2_FUNCS:
            rec.wrap(cv2, n, "cv2.")
        gc.callbacks.append(rec.on_gc)
        print(json.dumps({"pid": os.getpid(), "cv2_threads": cv2.getNumThreads()}), flush=True)
        time.sleep(a.pause)
        th = threading.Thread(target=rec.sampler, args=(threading.main_thread().ident, 0.01), daemon=True)
        th.start()
        for k in range(a.runs):
            rec.run = k
            clip = CLIPS[k % len(CLIPS)]
            done = [r["total_s"] for r in rec.runs if r["clip"] == clip]
            rec.limit = STALL_FACTOR * statistics.median(done) if done else a.stall_s
            w0 = time.time()
            t0 = rec.run_t0 = time.perf_counter()
            res = eval_samples.evaluate(clip, 1.5, 1)
            t1 = time.perf_counter()
            st = json.loads((Path(tmp) / "cases" / res["case_id"] / "timings.json").read_text())["stages"]
            rec.runs.append(
                {
                    "run": k,
                    "clip": clip,
                    "t0": t0,
                    "t1": t1,
                    "t0_wall": w0,
                    "t1_wall": time.time(),
                    "total_s": t1 - t0,
                    "stages": st,
                }
            )
            print(
                json.dumps(
                    {
                        "run": k,
                        "clip": clip,
                        "total_s": round(t1 - t0, 2),
                        "reconstruct_s": round(st.get("reconstruct", 0), 2),
                        "detect_s": round(st.get("detect_track", 0), 2),
                    }
                ),
                flush=True,
            )
        rec._stop.set()
        th.join()
    Path(a.out + ".json").write_text(
        json.dumps(
            {
                "command": " ".join(sys.argv),
                "pid": os.getpid(),
                "runs": rec.runs,
                "calls": rec.calls,
                "gc": rec.gc,
                "samples": rec.samples,
            }
        )
    )
    print(f"wrote {a.out}.json", flush=True)


if __name__ == "__main__":
    main()
