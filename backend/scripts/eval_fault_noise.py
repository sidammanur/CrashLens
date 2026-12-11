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

import numpy as np  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / "scripts"))

import eval_samples as es  # noqa: E402

from crashlens.evaluation import noise, provenance  # noqa: E402

SAMPLES = ("left-turn", "red-light", "rear-end") + tuple(
    f"expanded/{n}" for n in sorted(p.name for p in (BACKEND.parent / "samples" / "expanded").glob("*") if p.is_dir())
)  # the three README samples + the expanded set (scripts/scenarios.py; renders regenerated from truth.json)
MODELS = ("clean/realistic", "clean/oracle")
OUTCOMES = ("correct", "abstained", "wrong_driver", "right_driver_wrong_rule")


def load_models(pairs_path: Path) -> dict:
    per = json.loads(pairs_path.read_text())
    out = {}
    for key in MODELS:
        if key in per:
            ego = {s: (np.array(e), np.array(t)) for s, (e, t) in per[key]["ego_by_seq"].items()}
            out[key] = noise.model_from_pairs(per[key]["pairs"], ego)
    return out


def run(a) -> None:
    from crashlens import store, verdicts
    from crashlens.pipeline import facts as facts_stage
    from crashlens.pipeline.status import write_json_atomic

    header = provenance.header(" ".join(["python", "scripts/eval_fault_noise.py", *sys.argv[1:]]))
    models = load_models(a.pairs)
    if not models:
        sys.exit(f"no clean/realistic or clean/oracle pairs in {a.pairs}")
    scales = [float(s) for s in a.scales.split(",")]
    rng = np.random.default_rng(a.seed)
    rows, baseline, wrong = [], {}, []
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
        for mkey0, model in models.items():
            for shape in a.shapes.split(","):  # noqa: E111
                mkey = f"{mkey0}/{shape}"
                for scale in scales:
                    n = 1 if scale == 0 else a.trials
                    c: Counter = Counter()
                    for trial in range(n):
                        sp = noise.perturb(scene, model, scale, rng, smooth=shape == "smooth")
                        f = facts_stage.extract(sp, meta, recon, lights)
                        write_json_atomic(d / "facts.json", [x.model_dump() for x in f])
                        v = verdicts.get_verdict(case).model_dump()
                        out = es.verdict_outcome(res["expect"], v)
                        c[out] += 1
                        if out == "wrong_driver" and len(wrong) < 50:
                            wrong.append(
                                {
                                    "sample": name,
                                    "model": mkey,
                                    "scale": scale,
                                    "trial": trial,
                                    "split": v["split"],
                                    "fired": [
                                        (r["rule_id"], r["charges"], round(r["contribution"], 3))
                                        for r in v["fired_rules"]
                                    ],
                                    "facts": [(x["type"], x["actor"], x["value"]) for x in v["facts"]],
                                }
                            )
                    rows.append(
                        {
                            "sample": name,
                            "model": mkey,
                            "scale": scale,
                            "trials": n,
                            "tapped": bool(res.get("tapped")),
                            **{k: c[k] for k in OUTCOMES},
                        }  # fmt: skip
                    )
                    print(json.dumps(rows[-1]), flush=True)
    summary = []
    groups = {"all": lambda r: True, "auto-selected": lambda r: not r["tapped"], "tapped": lambda r: r["tapped"]}
    for (group, keep), mkey in ((g, m) for g in groups.items() for m in dict.fromkeys(r["model"] for r in rows)):
        for scale in scales:
            sel = [r for r in rows if r["model"] == mkey and r["scale"] == scale and keep(r)]
            if not sel:
                continue
            tot = sum(r["trials"] for r in sel)
            agg = {k: sum(r[k] for r in sel) for k in OUTCOMES}
            rates = {f"{k}_rate": round(v / tot, 4) if tot else None for k, v in agg.items()}
            summary.append({"group": group, "model": mkey, "scale": scale, "trials": tot,
                            "scenarios": len(sel), **agg, **rates})  # fmt: skip
    payload = {
        **header,
        "kind": "fault layer under real-world measurement error",
        "pairs": str(a.pairs),
        "trials_per_level": a.trials,
        "seed": a.seed,
        "scales": scales,
        "noise_models": models,
        "baseline": baseline,
        "rows": rows,
        "summary": summary,
        "wrong_driver_examples": wrong,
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
        "| Scenarios | Noise model | Scale | Trials | Correct | Abstained | Wrong driver | Right driver, wrong rule |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for s in p["summary"]:
        out.append(
            f"| {s['group']} ({s['scenarios']}) | {s['model']} | {s['scale']:g} | {s['trials']} | "
            f"{s['correct_rate']:.3f} | {s['abstained_rate']:.3f} | "
            f"{s['wrong_driver_rate']:.3f} | {s['right_driver_wrong_rule_rate']:.3f} |"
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
            f"| {r['sample']} | {r['model']} | {r['scale']:g} | {r['trials']} | {r['correct']} | {r['abstained']} | "
            f"{r['wrong_driver']} | {r['right_driver_wrong_rule']} |"
        )
    if p["wrong_driver_examples"]:
        out += ["", "## Wrong-driver trials (first 50)", ""]
        out += [
            f"- {w['sample']} {w['model']} x{w['scale']:g}: split {w['split']}, fired {w['fired']}"
            for w in p["wrong_driver_examples"]
        ]
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", type=Path, required=True)
    ap.add_argument("--trials", type=int, default=200)
    ap.add_argument("--scales", default="0,0.5,1,1.5,2")
    ap.add_argument("--samples", default=",".join(SAMPLES))
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--shapes", default="smooth,harsh", help="noise shapes: smooth (bias varies with distance), harsh")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
