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
            out.append(
                {
                    "total_s": round(total, 4),
                    "stages": timings,
                    "stage": res["status"]["stage"],
                    "a_speed": res.get("a_speed"),
                    "verdict_correct": res.get("verdict_correct"),
                }
            )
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
        p = subprocess.run(
            [sys.executable, __file__, "--child", clip, "--runs", str(runs)],
            env=env,
            cwd=BACKEND,
            capture_output=True,
            text=True,
            check=False,
        )
        line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("{")), None)
        if p.returncode != 0 or line is None:
            sys.exit(f"{clip} failed:\n{p.stderr[-3000:]}")
        c = json.loads(line)
        r = c["runs"]
        clips.append(
            {
                "clip": clip,
                "runs": len(r),
                "peak_rss_mb": c["peak_rss_mb"],
                "total_s": _median([x["total_s"] for x in r]),
                "stages_s": {s: _median([x["stages"].get(s) for x in r]) for s in STAGES},
                "a_speed_median_pct": _median([(x["a_speed"] or {}).get("median_pct") for x in r]),
                "verdict_correct": all(x["verdict_correct"] for x in r),
                "raw": r,
            }
        )
    per_clip_total = [c["total_s"] for c in clips]
    payload = {
        **header,
        "label": label,
        "flags": flags,
        "runs_per_clip": runs,
        "warmup_runs_discarded": 1,
        "clips": clips,
        "sum_of_median_totals_s": round(sum(per_clip_total), 3),
        "stages_sum_s": {s: round(sum(c["stages_s"][s] or 0 for c in clips), 4) for s in STAGES},
        "peak_rss_mb": max(c["peak_rss_mb"] for c in clips),
    }
    return provenance.write_results(f"bench_{label}", payload, markdown(payload))


def _child_once(clip: str, flags: dict[str, str]) -> dict:
    t0 = time.time()
    p = subprocess.run(
        [sys.executable, __file__, "--child", clip, "--runs", "1"],
        env={**os.environ, **flags},
        cwd=BACKEND,
        capture_output=True,
        text=True,
        check=False,
    )
    line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("{")), None)
    if p.returncode != 0 or line is None:
        sys.exit(f"{clip} {flags} failed:\n{p.stderr[-3000:]}")
    c = json.loads(line)
    return {**c["runs"][0], "peak_rss_mb": c["peak_rss_mb"], "t0": round(t0, 2), "t1": round(time.time(), 2)}


STALL_FACTOR = 2.0  # a clip run slower than this × its config's median for that clip is a stall


def flag_stalls(per: dict[str, list[dict]]) -> None:
    """Mark stalled clip runs in place: total > STALL_FACTOR × the median of the same config and clip over all rounds.
    Per clip, not per round sum, so a ~10 s stall on one short clip is not diluted by the other two. A round of a
    config is stalled if any of its clip runs is."""
    for rounds in per.values():
        for i in range(len(CLIPS)):
            med = statistics.median(r["clip_runs"][i]["total_s"] for r in rounds)
            for r in rounds:
                r["clip_runs"][i]["stalled"] = r["clip_runs"][i]["total_s"] > STALL_FACTOR * med
        for r in rounds:
            r["stalled"] = any(c["stalled"] for c in r["clip_runs"])


def round_robin(configs: list[tuple[str, dict[str, str]]], rounds: int, preflight: dict | None = None) -> Path:
    """Interleaved benchmark: every round runs every configuration once on every clip, in rotation. Each speedup is
    the median over rounds of (baseline time / config time) within the same round, so slow drift of the machine
    (heat, charging, background work) affects both sides of every ratio equally. The first config is the baseline."""
    from crashlens.evaluation import procmon

    header = provenance.header(" ".join(["python", "scripts/bench.py", *sys.argv[1:]]))
    per: dict[str, list[dict]] = {label: [] for label, _ in configs}
    mon = procmon.ProcMonitor({os.getpid()}).start()  # other processes' CPU every second; children excluded
    t_start = time.time()
    for r in range(rounds):
        order = configs[r % len(configs) :] + configs[: r % len(configs)]  # rotate who goes first each round
        for label, flags in order:
            runs = [_child_once(clip, flags) for clip in CLIPS]
            per[label].append(
                {
                    "round": r,
                    "total_s": round(sum(x["total_s"] for x in runs), 4),
                    "stages_s": {st: round(sum(x["stages"].get(st, 0) for x in runs), 4) for st in STAGES},
                    "peak_rss_mb": max(x["peak_rss_mb"] for x in runs),
                    "a_speed_median_pct": [(x["a_speed"] or {}).get("median_pct") for x in runs],
                    "verdicts_correct": all(x["verdict_correct"] for x in runs),
                    "clip_runs": [
                        {"clip": c, "total_s": x["total_s"], "t0": x["t0"], "t1": x["t1"]} for c, x in zip(CLIPS, runs)
                    ],
                }
            )
            print(f"round {r + 1}/{rounds} {label}: {per[label][-1]['total_s']} s", flush=True)
    samples = mon.stop()
    base = configs[0][0]
    flag_stalls(per)
    background = procmon.attribute(
        [
            {"label": f"{label} round {x['round'] + 1} {c['clip']}", **c}
            for label, v in per.items()
            for x in v
            for c in x["clip_runs"]
        ],
        samples,
        procmon.thermal_levels(t_start, time.time()),
    )
    summary = []
    for label, flags in configs:
        ratios = [b["total_s"] / x["total_s"] for b, x in zip(per[base], per[label])]
        clean = [
            b["total_s"] / x["total_s"] for b, x in zip(per[base], per[label]) if not (b["stalled"] or x["stalled"])
        ]
        summary.append(
            {
                "label": label,
                "flags": flags,
                "total_s_median": _median([x["total_s"] for x in per[label]]),
                "stages_s_median": {st: _median([x["stages_s"][st] for x in per[label]]) for st in STAGES},
                "speedup_vs_baseline_median": round(statistics.median(ratios), 3),
                "speedup_range": [round(min(ratios), 3), round(max(ratios), 3)],
                "stalled_clip_runs": sum(c["stalled"] for x in per[label] for c in x["clip_runs"]),
                "stalled_rounds": [x["round"] for x in per[label] if x["stalled"]],
                "total_s_median_excl_stalled": _median([x["total_s"] for x in per[label] if not x["stalled"]]),
                # rounds where neither this config nor the baseline stalled (the ratio is within a round)
                "speedup_excl_stalled_median": round(statistics.median(clean), 3) if clean else None,
                "speedup_excl_stalled_rounds": len(clean),
                "peak_rss_mb": max(x["peak_rss_mb"] for x in per[label]),
                "a_speed_median_pct": per[label][0]["a_speed_median_pct"],
                "verdicts_correct_all_rounds": all(x["verdicts_correct"] for x in per[label]),
            }
        )
    n_runs = sum(len(x["clip_runs"]) for v in per.values() for x in v)
    n_stall = sum(x["stalled_clip_runs"] for x in summary)
    stalls = {
        "rule": f"clip run > {STALL_FACTOR:g}x the median of the same config and clip",
        "clip_runs": n_runs,
        "stalled": n_stall,
        "rate": round(n_stall / n_runs, 4) if n_runs else None,
    }
    payload = {
        **header,
        "kind": "round-robin",
        "rounds": rounds,
        "clips": list(CLIPS),
        "baseline": base,
        "preflight": preflight,
        "stalls": stalls,
        "summary": summary,
        "background": background,
        "raw": per,
        "procmon": {
            "period_s": mon.period,
            "top_n": procmon.TOP_N,
            "samples_file": f"bench_rr_{header['git_sha']}{'-dirty' if header.get('dirty') else ''}_procs.json",
        },
    }
    # raw per-process samples name the user's apps: kept out of the committed results file (gitignored *_procs.json)
    (provenance.RESULTS_DIR / payload["procmon"]["samples_file"]).write_text(
        json.dumps({"period_s": mon.period, "samples": samples})
    )
    m = header["machine"]
    md = [
        f"# Interleaved benchmark ({rounds} rounds)",
        "",
        f"- git `{header['git_sha']}`{' (dirty tree)' if header.get('dirty') else ''} · {header['created_at']} · "
        f"`{header['command']}`",
        f"- machine: {m.get('chip')} ({m.get('cpu_cores_performance')}P+{m.get('cpu_cores_efficiency')}E CPU, "
        f"{m.get('gpu_cores')}-core GPU, {m.get('ram_gb')} GB, {m.get('power')}) · {m.get('os')}",
        *([f"- preflight warnings: {'; '.join(preflight['warnings'])}"] if preflight and preflight["warnings"] else []),
        "- each round runs every config once per clip (fresh process: 1 warm-up + 1 timed run); totals are the sum "
        "over "
        f"the {len(CLIPS)} clips; speedup = median over rounds of baseline/config within a round",
        f"- **stalls ({stalls['rule']}): {n_stall} of {n_runs} clip runs ({100 * (stalls['rate'] or 0):.1f} %)**. "
        "Stalled runs stay in every median below; the 'excl. stalled' columns drop rounds where this config or the "
        "baseline stalled",
        "",
        "| Config | Median total (s) | Speedup vs baseline (median, range) | Stalled clip runs (rounds) | Excl. "
        "stalled: total (s) · speedup (rounds) | detect_track | reconstruct | extract_frames | Peak RSS (MB) | "
        "Own-speed error | Verdicts |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for x in summary:
        st = x["stages_s_median"]
        md.append(
            f"| {x['label']} | {x['total_s_median']} | {x['speedup_vs_baseline_median']}× "
            f"({x['speedup_range'][0]}–{x['speedup_range'][1]}) | "
            f"{x['stalled_clip_runs']} ({', '.join(str(r + 1) for r in x['stalled_rounds']) or 'none'}) | "
            f"{x['total_s_median_excl_stalled']} · {x['speedup_excl_stalled_median']}× "
            f"({x['speedup_excl_stalled_rounds']}) | "
            f"{st['detect_track']} | {st['reconstruct']} | {st['extract_frames']} | {x['peak_rss_mb']} | "
            f"{' / '.join(f'{v} %' for v in x['a_speed_median_pct'])} | "
            f"{'all correct' if x['verdicts_correct_all_rounds'] else 'NOT all correct'} |"
        )
    md += ["", *procmon.markdown(background)]
    return provenance.write_results("bench_rr", payload, "\n".join(md) + "\n")


def headline(payload: dict, label: str, path: Path) -> str:
    """The one line to quote: baseline -> <label>, median speedup over rounds and its spread."""
    x = next(s for s in payload["summary"] if s["label"] == label)
    lo, hi = x["speedup_range"]
    warn = payload.get("preflight") and payload["preflight"]["warnings"]
    st = payload.get("stalls")
    stall_txt = ""
    if st is not None:  # older results files have no stall data
        excl = x["speedup_excl_stalled_median"]
        excl_txt = f"{excl}x over {x['speedup_excl_stalled_rounds']} rounds" if excl else "n/a (every round stalled)"
        stall_txt = (
            f" · stalls {st['stalled']}/{st['clip_runs']} clip runs ({100 * st['rate']:.1f} %)"
            f" · excl. stalled rounds: median {excl_txt}"
        )
    return (
        f"END-TO-END {payload['baseline']} -> {label}: median {x['speedup_vs_baseline_median']}x "
        f"(range {lo}-{hi}x over {payload['rounds']} rounds; {payload['summary'][0]['total_s_median']} s -> "
        f"{x['total_s_median']} s for {len(payload['clips'])} clips){stall_txt}"
        f" · power: {(payload.get('machine') or {}).get('power') or 'unknown'} · {path}"
        + (f" · NOT CLEAN: {len(warn)} preflight warning(s)" if warn else "")
    )


def markdown(b: dict) -> str:
    m = b["machine"]
    lines = [
        f"# Benchmark: {b['label']}",
        "",
        f"- git `{b['git_sha']}`{' (dirty tree)' if b.get('dirty') else ''} · {b['created_at']} · `{b['command']}`",
        f"- machine: {m.get('chip')} ({m.get('cpu_cores_performance')}P+{m.get('cpu_cores_efficiency')}E CPU, "
        f"{m.get('gpu_cores')}-core GPU, {m.get('ram_gb')} GB, {m.get('power') or 'power n/a'}) · {m.get('os')} · "
        f"Python {m.get('python')} · "
        f"torch {m['versions'].get('torch')} · OpenCV {m['versions'].get('opencv')}",
        f"- flags: {b['flags'] or 'none'} · median of {b['runs_per_clip']} runs per clip after 1 discarded warm-up",
        "",
        "| Clip | Total (s) | " + " | ".join(STAGES) + " | Peak RSS (MB) | Own-speed median error | Verdict |",
        "|---" * (len(STAGES) + 5) + "|",
    ]
    for c in b["clips"]:
        lines.append(
            f"| {c['clip']} | {c['total_s']} | "
            + " | ".join(str(c["stages_s"][s]) for s in STAGES)
            + f" | {c['peak_rss_mb']} | {c['a_speed_median_pct']} % | "
            f"{'correct' if c['verdict_correct'] else 'WRONG'} |"
        )
    lines.append(
        f"| **all clips** | {b['sum_of_median_totals_s']} | "
        + " | ".join(str(b["stages_sum_s"][s]) for s in STAGES)
        + f" | {b['peak_rss_mb']} | | |"
    )
    return "\n".join(lines) + "\n"


def compare(a_path: Path, b_path: Path) -> str:
    a, b = json.loads(a_path.read_text()), json.loads(b_path.read_text())
    ka, kb = provenance.machine_key(a["machine"]), provenance.machine_key(b["machine"])
    if ka != kb:
        sys.exit(f"refusing to compare runs from different machines:\n  {a_path.name}: {ka}\n  {b_path.name}: {kb}")
    pa, pb = a["machine"].get("power"), b["machine"].get("power")
    if pa != pb:  # laptops throttle differently on battery: same chip, different machine for timing purposes
        sys.exit(f"refusing to compare runs on different power sources: {a_path.name} on {pa}, {b_path.name} on {pb}")
    lines = [
        f"# {a['label']} -> {b['label']}",
        "",
        f"machine: {a['machine'].get('chip')} · git {a['git_sha']} -> {b['git_sha']}",
        "",
        "| Stage | Before (s) | After (s) | Speedup |",
        "|---|---|---|---|",
    ]
    for s in (*STAGES, "total"):
        x = a["sum_of_median_totals_s"] if s == "total" else a["stages_sum_s"][s]
        y = b["sum_of_median_totals_s"] if s == "total" else b["stages_sum_s"][s]
        sp = f"{x / y:.2f}x" if x and y else "n/a"
        lines.append(f"| {s} | {x} | {y} | {sp} |")
    acc = [
        (c["clip"], ca["a_speed_median_pct"], c["a_speed_median_pct"], c["verdict_correct"])
        for ca, c in zip(a["clips"], b["clips"])
    ]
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
    ap.add_argument(
        "--round-robin",
        nargs="+",
        default=None,
        metavar="LABEL=FLAGS",
        help='interleaved configs, first = baseline, e.g. "base=" "mem=CRASHLENS_FRAMES=memory"',
    )
    ap.add_argument("--preflight", action="store_true", help="check power, thermal, load and memory first; warn loudly")
    ap.add_argument("--require-ac", action="store_true", help='off AC power, warn and continue only on typed "yes"')
    ap.add_argument(
        "--headline", default=None, help="round-robin config for the one-line end-to-end result (default: last)"
    )
    a = ap.parse_args()
    if a.child:
        child(a.child, a.runs)
        return
    if a.compare:
        print(compare(*a.compare))
        return
    if a.require_ac:
        from crashlens.evaluation import preflight

        if not preflight.require_ac():
            sys.exit(1)
    if a.round_robin:
        configs = []
        for spec in a.round_robin:
            label, _, flags = spec.partition("=")
            configs.append((label, dict(f.split("=", 1) for f in flags.split())))
        pre = None
        if a.preflight:
            from crashlens.evaluation import preflight

            lines, warn = preflight.check()
            print(preflight.banner(lines, warn), flush=True)
            if warn:
                print("starting in 15 s anyway; Ctrl-C to abort and fix the above", flush=True)
                time.sleep(15)
            pre = {"report": lines, "warnings": warn}
        path = round_robin(configs, a.runs, pre)
        print(path.with_suffix(".md").read_text())
        print(f"wrote {path}")
        print(headline(json.loads(path.read_text()), a.headline or configs[-1][0], path))
        return
    if a.runs < 5:
        sys.exit("use at least 5 runs per clip")
    flags = dict(f.split("=", 1) for f in a.flags)
    path = run(a.label, a.runs, flags)
    print(path.with_suffix(".md").read_text())
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
