"""Fault-layer reliability under real-world measurement error.

No public dataset pairs crash video with fault outcomes, so the fault layer is tested synthetically: each rendered
sample (samples/<name>) goes through the real pipeline once (as in make eval: upload, impact, detection,
calibration with 1.5 px click noise, reconstruction), then its reconstructed scene is perturbed many times with
the error measured on real driving data (scripts/eval_real.py -> backend/data/eval_real/kitti_<sha>/pairs.json)
and the facts, rules and verdict are recomputed for every perturbation. Outcomes per trial: correct, abstained,
wrong_driver (the driver not at fault carries half or more), right_driver_wrong_rule.

  python scripts/eval_fault_noise.py --pairs data/eval_real/kitti_<sha>/pairs.json [--trials 200]

Scales multiply the measured error (0 = the reconstruction as is, 1 = as measured). Writes
results/fault_noise_<sha>.{json,md}. The cases are made in a temporary data folder, never backend/data/cases.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

_DATA = tempfile.mkdtemp(prefix="crashlens_fault_noise_")
os.environ["CRASHLENS_DATA_DIR"] = _DATA  # before any crashlens import: store reads it at import time

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import numpy as np  # noqa: E402

import eval_samples as es  # noqa: E402

from crashlens.fault import error_model as em  # noqa: E402
from crashlens.evaluation import noise, provenance  # noqa: E402

_SAMPLES_DIR = BACKEND.parent / "samples"
_FIRST = ("left-turn", "red-light", "rear-end")  # the README samples, first (the order fixes each scenario's draws)
_TOP = {(_SAMPLES_DIR / n / "truth.json").read_text(): n for n in sorted(p.name for p in _SAMPLES_DIR.iterdir()
                                                                          if (p / "truth.json").is_file())}
_EXPANDED = tuple(
    # a promoted scenario runs under its README name
    _TOP.get((_SAMPLES_DIR / "expanded" / n / "truth.json").read_text(), f"expanded/{n}")
    for n in sorted(p.name for p in (_SAMPLES_DIR / "expanded").glob("*") if p.is_dir())
)
SAMPLES = _FIRST + _EXPANDED + tuple(n for n in _TOP.values() if n not in _FIRST and n not in _EXPANDED)
# Each rendered scenario once, in the order of the published runs: an expanded scenario promoted to a README sample
# (expanded/cut-in -> lane-change) keeps its place, so every other scenario gets the same random draws as before.
MODELS = ("clean/realistic", "clean/realistic_lowconf", "clean/oracle")  # painted / low-confidence corners / oracle
EXAMPLES = {"wrong_driver": 10, "right_driver_wrong_rule": 5, "correct": 2, "abstained": 2}  # kept per scenario+level
OUTCOMES = ("correct", "abstained", "wrong_driver", "right_driver_wrong_rule")
LOW = ("correct_low", "wrong_driver_low", "right_driver_wrong_rule_low")  # of those, labelled low confidence in the UI


SOURCES = {  # calibration source -> (which pairs file, which mode in it, the case's calibration_source for margins)
    "clicked": ("clicked", "clean/ideal", "clicked"),  # AV2 ideal clicks + 3 px jitter (held out)
    "auto": ("kitti", "clean/realistic", "auto"),  # KITTI-TEST automatic corners on paint
    "low_confidence": ("kitti", "clean/realistic_lowconf", "low_confidence"),  # KITTI-TEST, one curb-side sequence
    "oracle": ("kitti", "clean/oracle", "auto"),  # true calibration, realistic margins
}


def load_models(pairs: dict[str, Path]) -> dict:
    """The measured error model per calibration source (only sources whose pairs file and mode exist)."""
    files = {k: json.loads(v.read_text()) for k, v in pairs.items() if v is not None}
    out = {}
    for src, (f, key, _) in SOURCES.items():
        per = files.get(f, {})
        if key in per:
            ego = {s: (np.array(e), np.array(t)) for s, (e, t) in per[key]["ego_by_seq"].items()}
            out[src] = noise.model_from_pairs(per[key]["pairs"], ego)
    return out


def run(a) -> None:
    from crashlens import store, verdicts
    from crashlens.pipeline import facts as facts_stage
    from crashlens.pipeline.status import write_json_atomic

    header = provenance.header(" ".join(["python", "scripts/eval_fault_noise.py", *sys.argv[1:]]))
    models = load_models({"kitti": a.pairs, "clicked": a.clicked_pairs})
    if not models:
        sys.exit(f"no clean/realistic or clean/oracle pairs in {a.pairs}")
    rng = np.random.default_rng(a.seed)
    rows, baseline, examples = [], {}, []
    t0 = time.time()
    for name in a.samples.split(","):
        res = es.evaluate(name, 1.5, 1)
        baseline[name] = {k: res.get(k) for k in ("outcome", "split", "fired", "expect", "tapped")}
        if res["status"]["stage"] != "done":
            baseline[name]["error"] = res["status"].get("message")
            continue
        case = res["case_id"]
        d = store.case_dir(case)
        scene = json.loads((d / "scene.json").read_text())
        recon = json.loads((d / "recon.json").read_text())
        lights = json.loads((d / "lights.json").read_text())["states"]
        meta = store.load_case(case)
        levels = [("baseline", "smooth", 0.0)] + [
            tuple(lv.split(":")[:2]) + (float(lv.split(":")[2]),) for lv in a.levels.split(",")
        ]
        for mkey0, shape, scale in levels:
            model = models.get(mkey0) or next(iter(models.values()))
            if mkey0 != "baseline" and mkey0 not in models:
                continue
            mkey = "baseline" if scale == 0 else f"{mkey0}/{shape}"
            # the case's calibration source decides its margins (crashlens/fault/error_model.use)
            rec = dict(recon, calibration_source=SOURCES[mkey0][2]) if mkey0 in SOURCES else recon
            n = 1 if scale == 0 else a.trials
            c: Counter = Counter()
            kept: Counter = Counter()
            for trial in range(n):
                sp = noise.perturb(scene, model, scale, rng, smooth=shape == "smooth", lane_model=em.LANE)
                f = facts_stage.extract(sp, meta, rec, lights)
                write_json_atomic(d / "facts.json", [x.model_dump() for x in f])
                v = verdicts.get_verdict(case).model_dump()
                out = es.verdict_outcome(res["expect"], v)
                c[out] += 1
                if v.get("split") and v.get("confidence_level") == "low":
                    c[f"{out}_low"] += 1
                if kept[out] < EXAMPLES.get(out, 0):
                    kept[out] += 1
                    examples.append({
                        "sample": name, "model": mkey, "scale": scale, "trial": trial, "outcome": out,
                        "split": v["split"], "confidence_level": v.get("confidence_level"),
                        "confidence_reasons": v.get("confidence_reasons"),
                        "fired": [(r["rule_id"], r["charges"], round(r["contribution"], 3)) for r in v["fired_rules"]],
                        "facts": [(x["type"], x["actor"], x["value"]) for x in v["facts"]],
                    })  # fmt: skip
            rows.append({"sample": name, "model": mkey, "scale": scale, "trials": n, "tapped": bool(res.get("tapped")),
                         **{k: c[k] for k in OUTCOMES + LOW}})  # fmt: skip
            print(json.dumps(rows[-1]), flush=True)
    summary = []
    groups = {"all": lambda r: True, "auto-selected": lambda r: not r["tapped"], "tapped": lambda r: r["tapped"]}
    levels_seen = list(dict.fromkeys((r["model"], r["scale"]) for r in rows))
    for (group, keep), (mkey, scale) in ((g, lv) for g in groups.items() for lv in levels_seen):
        if True:
            sel = [r for r in rows if r["model"] == mkey and r["scale"] == scale and keep(r)]
            if not sel:
                continue
            tot = sum(r["trials"] for r in sel)
            agg = {k: sum(r[k] for r in sel) for k in OUTCOMES}
            rates = {f"{k}_rate": round(v / tot, 4) if tot else None for k, v in agg.items()}
            agg.update({k: sum(r.get(k, 0) for r in sel) for k in LOW})
            summary.append({"group": group, "model": mkey, "scale": scale, "trials": tot,
                            "scenarios": len(sel), **agg, **rates})  # fmt: skip
    payload = {
        **header,
        "kind": "fault layer under real-world measurement error",
        "pairs": str(a.pairs),
        "trials_per_level": a.trials,
        "seed": a.seed,
        "levels": a.levels,
        "noise_models": models,
        "baseline": baseline,
        "rows": rows,
        "summary": summary,
        "examples": examples,
        "wall_time_s": round(time.time() - t0),
    }
    path = provenance.write_results("fault_noise", payload, markdown(payload))
    print(f"wrote {path}")


def markdown(p: dict) -> str:
    m = p["machine"]
    out = [
        "# Fault layer under real-world measurement error",
        "",
        f"Commit `{p['git_sha']}`{' (dirty)' if p['dirty'] else ''} · {p['created_at']} · {m.get('chip', '')} · "
        f"`{p['command']}` · {p['wall_time_s']} s",
        "",
        f"Noise measured on KITTI ({p['pairs']}); {p['trials_per_level']} trials per sample and level, "
        f"seed {p['seed']}.",
        "Scale = multiple of the measured error (0 = the reconstruction as is).",
        "",
        "Counts; in brackets, how many of them the UI labels low confidence.",
        "",
        "| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in p["summary"]:
        out.append(
            f"| {s['group']} ({s['scenarios']}) | {s['model']} | {s['scale']:g} | {s['trials']} | "
            f"{s['correct']} ({s['correct_low']} low) | {s['abstained']} | "
            f"{s['wrong_driver']} ({s['wrong_driver_low']} low) | "
            f"{s['right_driver_wrong_rule']} ({s['right_driver_wrong_rule_low']} low) |"
        )
    out += [
        "",
        "## Per sample",
        "",
        "| Sample | Model | Scale | Trials | Correct | Abstained | Wrong driver | Wrong rule |",
    ]
    out += ["|---|---|---|---|---|---|---|---|"]
    for r in p["rows"]:
        out.append(
            f"| {r['sample']} | {r['model']} | {r['scale']:g} | {r['trials']} | {r['correct']} ({r['correct_low']}) | "
            f"{r['abstained']} | {r['wrong_driver']} ({r['wrong_driver_low']}) | {r['right_driver_wrong_rule']} |"
        )
    wrong = [e for e in p["examples"] if e["outcome"] == "wrong_driver"]
    if wrong:
        out += ["", "## Wrong-driver trials (up to 10 per scenario and level)", ""]
        out += [
            f"- {w['sample']} {w['model']} x{w['scale']:g}: split {w['split']}, {w.get('confidence_level')} "
            f"confidence, fired {w['fired']}"
            for w in wrong
        ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=Path, required=True, help="KITTI-TEST pairs (auto, low_confidence, oracle)")
    ap.add_argument("--clicked-pairs", type=Path, default=None, help="AV2 ideal-click + 3 px jitter pairs (clicked)")
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--samples", default=",".join(SAMPLES))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument(
        "--levels",
        default="clicked:smooth:1,clicked:harsh:1,clicked:smooth:2,auto:smooth:1,auto:harsh:1,auto:smooth:2,"
        "oracle:smooth:1,low_confidence:smooth:1",
        help="source:shape:scale, comma-separated; source: clicked, auto, low_confidence, oracle",
    )
    run(ap.parse_args())


if __name__ == "__main__":
    main()
