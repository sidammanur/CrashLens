"""Nothing on the site may show a verdict the code doesn't produce. For every sample the viewer ships
(frontend/public/samples/index.json), a fresh pipeline run in the same configuration (its recorded click noise and
seed) must give the committed data back: the caption, the abstention note, the verdict, the reconstruction and the
measured error.

It runs the whole pipeline once per sample (about a minute each), so it is opt-in:
  make check-samples        (CRASHLENS_SAMPLE_CHECK=1 pytest tests/test_samples_match_pipeline.py)
"""

import json
import shutil
import math
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend" / "public" / "samples"
INDEX = json.loads((PUBLIC / "index.json").read_text())["samples"]

pytestmark = pytest.mark.skipif(os.environ.get("CRASHLENS_SAMPLE_CHECK") != "1",
                                reason="runs the pipeline per sample: make check-samples")  # fmt: skip


@pytest.fixture(autouse=True)
def _no_yolo():
    """Overrides conftest's empty detector: this check runs the real pipeline, detector included."""
    return None


@pytest.fixture
def fresh_data(_tmp_data_dir):
    """conftest's per-test temporary data folder (never backend/data/), and the eval scripts on the path."""
    sys.path.insert(0, str(ROOT / "backend" / "scripts"))
    return _tmp_data_dir


# What the site shows must match exactly. The reconstruction is compared within a tolerance: the detector's floating
# point differs by platform (MPS on a Mac, CPU on CI's Linux), measured at up to 1 mm and 0.001 m/s on these samples.
POS_TOL_M, SPEED_TOL_MS, T_TOL_S = 0.05, 0.05, 0.05


def _tracks_close(a: list[dict], b: list[dict]) -> str | None:
    """None when the two scenes' vehicles agree within the tolerances, else what differs."""
    if [v["id"] for v in a] != [v["id"] for v in b]:
        return "different vehicles"
    for va, vb in zip(a, b):
        if len(va["track"]) != len(vb["track"]):
            return f"{va['id']}: {len(va['track'])} vs {len(vb['track'])} samples"
        for p, q in zip(va["track"], vb["track"]):
            if p.get("kind") != q.get("kind") or abs(p["t"] - q["t"]) > T_TOL_S:
                return f"{va['id']} at t={p['t']}: sample kind or time differs"
            if math.hypot(p["x"] - q["x"], p["y"] - q["y"]) > POS_TOL_M or abs(p["speed"] - q["speed"]) > SPEED_TOL_MS:
                return f"{va['id']} at t={p['t']}: position or speed differs beyond tolerance"
    return None


def _verdict_summary(v: dict) -> dict:
    return {"status": v["status"], "split": v["split"], "split_range": v.get("split_range"),
            "fired": sorted((r["rule_id"], r["charges"]) for r in v.get("fired_rules", []))}  # fmt: skip


@pytest.mark.parametrize("item", INDEX, ids=[s["slug"] for s in INDEX])
def test_the_committed_sample_matches_a_fresh_run(item, fresh_data):
    import eval_samples as es
    import sample_viewer as sv
    from fastapi.testclient import TestClient

    from crashlens.api import app
    from crashlens.samples import abstain_note, caption

    from crashlens.samples import source

    res = es.evaluate(source(item["slug"]), item["run"]["click_noise_px"], item["run"]["seed"])
    keep = os.environ.get("CRASHLENS_SAMPLE_KEEP")  # CI: keep the fresh run's case files to compare platforms
    if keep and res.get("case_id"):
        shutil.copytree(fresh_data / "cases" / res["case_id"], Path(keep) / item["slug"], dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.mp4", "frames-*", "thumbs"))
    assert res["status"]["stage"] == "done", res["status"]
    case = res["case_id"]
    c = TestClient(app)
    verdict = c.get(f"/cases/{case}/verdict").json()
    scene = c.get(f"/cases/{case}/scene").json()
    out = PUBLIC / item["slug"]
    committed_verdict = json.loads((out / "verdict.json").read_text())
    committed_scene = json.loads((out / "scene.json").read_text())

    assert item["caption"] == caption(verdict), "the caption the site shows"
    assert item.get("abstain_note") == abstain_note(verdict), "the abstention note the site shows"
    assert _verdict_summary(committed_verdict) == _verdict_summary(verdict), "the shipped verdict"
    # The shipped samples are generated on CI's Linux runner (the detector's floating point differs slightly on other
    # machines even with identical decoded frames), so the 5 cm numeric checks below run there, where they hold
    # exactly; everything the site says (status, caption, note, verdict, rules) is checked on every machine above.
    if sys.platform != "linux":
        return
    assert _tracks_close(committed_scene["vehicles"], scene["vehicles"]) is None, \
        f"the shipped reconstruction: {_tracks_close(committed_scene['vehicles'], scene['vehicles'])}"
    assert abs(committed_scene["impact"]["t"] - scene["impact"]["t"]) <= T_TOL_S, "the shipped impact time"
    truth = json.loads((ROOT / "samples" / source(item["slug"]) / "truth.json").read_text())
    fresh_err = sv.truth_overlay(scene, truth)["error"]
    assert (item["error"] is None) == (fresh_err is None), "the measured error chip"
    if fresh_err:
        assert abs(item["error"]["b_rel_m"] - fresh_err["b_rel_m"]) <= POS_TOL_M, "the measured error chip"
