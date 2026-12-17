"""Nothing on the site may show a verdict the code doesn't produce. For every sample the viewer ships
(frontend/public/samples/index.json), a fresh pipeline run in the same configuration (its recorded click noise and
seed) must give the committed data back: the caption, the abstention note, the verdict, the reconstruction and the
measured error.

It runs the whole pipeline once per sample (about a minute each), so it is opt-in:
  make check-samples        (CRASHLENS_SAMPLE_CHECK=1 pytest tests/test_samples_match_pipeline.py)
"""

import json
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

    res = es.evaluate(item["slug"], item["run"]["click_noise_px"], item["run"]["seed"])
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
    assert committed_scene["vehicles"] == scene["vehicles"] and committed_scene["impact"] == scene["impact"], \
        "the shipped reconstruction"
    truth = json.loads((ROOT / "samples" / item["slug"] / "truth.json").read_text())
    assert item["error"] == sv.truth_overlay(scene, truth)["error"], "the measured error chip"
