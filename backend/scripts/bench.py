"""Pipeline benchmark: per-stage time, total, peak memory and accuracy on a fixed clip set.

Each clip runs in its own process: one warm-up run (discarded: loads the model, warms caches), then --runs timed
runs of the full pipeline (upload -> ingest -> frames -> detection -> calibration -> reconstruction -> facts ->
verdict) with fixed calibration clicks (noise 1.5 px, seed 1). Stage times come from each case's timings.json.
Optimisation flags are environment variables (see docs/perf-notes.md), passed as KEY=VALUE arguments.

  python scripts/bench.py --label baseline
  python scripts/bench.py --label mps CRASHLENS_DEVICE=mps
  python scripts/bench.py --compare results/bench_baseline_<sha>.json results/bench_mps_<sha>.json

Writes results/bench_<label>_<sha>.json and .md. --compare refuses runs from different machines.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))

from crashlens.evaluation import provenance  # noqa: E402

CLIPS = ("left-turn", "red-light", "rear-end")  # fixed set: every rendered sample in the repo
STAGES = ("ingest", "extract_frames", "crop_excerpt", "detect_track", "reconstruct", "facts")


def _peak_rss_mb() -> float:
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(r / 2**20 if sys.platform == "darwin" else r / 2**10, 1)  # bytes on macOS, KiB on Linux


def child(clip: str, runs: int) -> None:
    """Runs inside the per-clip process; prints one JSON line."""
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CRASHLENS_DATA_DIR"] = tmp
        from crashlens import store

        store.DATA_DIR = Path(tmp)
        import eval_samples

        out = []
        for k in range(runs + 1):
            t0 = time.perf_counter()
            res = eval_samples.evaluate(clip, 1.5, 1)
            total = time.perf_counter() - t0
            timings = json.loads((Path(tmp) / "cases" / res["case_id"] / "timings.json").read_text())["stages"]
            if k == 0:
                continue  # warm-up
            out.append({"total_s": round(total, 4), "stages": timings, "stage": res["status"]["stage"],
                        "a_speed": res.get("a_speed"), "verdict_correct": res.get("verdict_correct")})
    print(json.dumps({"clip": clip, "runs": out, "peak_rss_mb": _peak_rss_mb()}))


def _median(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def run(label: str, runs: int, flags: dict[str, str]) -> Path:
    header = provenance.header(" ".join(["python", "scripts/bench.py", *sys.argv[1:]]))
    env = {**os.environ, **flags}
    clips = []
    for clip in CLIPS:
        print(f"{label}: {clip} (1 warm-up + {runs} runs)", flush=True)
        p = subprocess.run([sys.executable, __file__, "--child", clip, "--runs", str(runs)], env=env, cwd=BACKEND,
                           capture_output=True, text=True, check=False)
        line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("{")), None)
        if p.returncode != 0 or line is None:
            sys.exit(f"{clip} failed:\n{p.stderr[-3000:]}")
        c = json.loads(line)
        r = c["runs"]
        clips.append({"clip": clip, "runs": len(r), "peak_rss_mb": c["peak_rss_mb"],
                      "total_s": _median([x["total_s"] for x in r]),
                      "stages_s": {s: _median([x["stages"].get(s) for x in r]) for s in STAGES},
                      "a_speed_median_pct": _median([(x["a_speed"] or {}).get("median_pct") for x in r]),
                      "verdict_correct": all(x["verdict_correct"] for x in r),
                      "raw": r})
    per_clip_total = [c["total_s"] for c in clips]
    payload = {**header, "label": label, "flags": flags, "runs_per_clip": runs, "warmup_runs_discarded": 1,
               "clips": clips, "sum_of_median_totals_s": round(sum(per_clip_total), 3),
               "stages_sum_s": {s: round(sum(c["stages_s"][s] or 0 for c in clips), 4) for s in STAGES},
               "peak_rss_mb": max(c["peak_rss_mb"] for c in clips)}
    return provenance.write_results(f"bench_{label}", payload, markdown(payload))


def markdown(b: dict) -> str:
    m = b["machine"]
    lines = [f"# Benchmark: {b['label']}", "",
             f"- git `{b['git_sha']}`{' (dirty tree)' if b.get('dirty') else ''} · {b['created_at']} · `{b['command']}`",
             f"- machine: {m.get('chip')} ({m.get('cpu_cores_performance')}P+{m.get('cpu_cores_efficiency')}E CPU, "
             f"{m.get('gpu_cores')}-core GPU, {m.get('ram_gb')} GB, {m.get('power') or 'power n/a'}) · {m.get('os')} · Python {m.get('python')} · "
             f"torch {m['versions'].get('torch')} · OpenCV {m['versions'].get('opencv')}",
             f"- flags: {b['flags'] or 'none'} · median of {b['runs_per_clip']} runs per clip after 1 discarded warm-up", "",
             "| Clip | Total (s) | " + " | ".join(STAGES) + " | Peak RSS (MB) | Own-speed median error | Verdict |",
             "|---" * (len(STAGES) + 5) + "|"]
    for c in b["clips"]:
        lines.append(f"| {c['clip']} | {c['total_s']} | " + " | ".join(str(c['stages_s'][s]) for s in STAGES)
                     + f" | {c['peak_rss_mb']} | {c['a_speed_median_pct']} % | {'correct' if c['verdict_correct'] else 'WRONG'} |")
    lines.append(f"| **all clips** | {b['sum_of_median_totals_s']} | " + " | ".join(str(b['stages_sum_s'][s]) for s in STAGES)
                 + f" | {b['peak_rss_mb']} | | |")
    return "\n".join(lines) + "\n"


def compare(a_path: Path, b_path: Path) -> str:
    a, b = json.loads(a_path.read_text()), json.loads(b_path.read_text())
    ka, kb = provenance.machine_key(a["machine"]), provenance.machine_key(b["machine"])
    if ka != kb:
        sys.exit(f"refusing to compare runs from different machines:\n  {a_path.name}: {ka}\n  {b_path.name}: {kb}")
    pa, pb = a["machine"].get("power"), b["machine"].get("power")
    if pa != pb:  # laptops throttle differently on battery: same chip, different machine for timing purposes
        sys.exit(f"refusing to compare runs on different power sources: {a_path.name} on {pa}, {b_path.name} on {pb}")
    lines = [f"# {a['label']} -> {b['label']}", "", f"machine: {a['machine'].get('chip')} · git {a['git_sha']} -> {b['git_sha']}", "",
             "| Stage | Before (s) | After (s) | Speedup |", "|---|---|---|---|"]
    for s in (*STAGES, "total"):
        x = a["sum_of_median_totals_s"] if s == "total" else a["stages_sum_s"][s]
        y = b["sum_of_median_totals_s"] if s == "total" else b["stages_sum_s"][s]
        sp = f"{x / y:.2f}x" if x and y else "n/a"
        lines.append(f"| {s} | {x} | {y} | {sp} |")
    acc = [(c["clip"], ca["a_speed_median_pct"], c["a_speed_median_pct"], c["verdict_correct"])
           for ca, c in zip(a["clips"], b["clips"])]
    lines += ["", "| Clip | Own-speed error before | after | Verdict after |", "|---|---|---|---|"]
    lines += [f"| {n} | {x} % | {y} % | {'correct' if v else 'WRONG'} |" for n, x, y, v in acc]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("flags", nargs="*", help="KEY=VALUE environment flags for this configuration")
    ap.add_argument("--label", default="baseline")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--child", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--compare", nargs=2, type=Path, default=None)
    a = ap.parse_args()
    if a.child:
        child(a.child, a.runs)
        return
    if a.compare:
        print(compare(*a.compare))
        return
    if a.runs < 5:
        sys.exit("use at least 5 runs per clip")
    flags = dict(f.split("=", 1) for f in a.flags)
    path = run(a.label, a.runs, flags)
    print(path.with_suffix(".md").read_text())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
