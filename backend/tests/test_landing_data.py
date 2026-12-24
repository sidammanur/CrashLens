"""The landing page's data is rebuilt from the real sources, and the wrong-driver totals are the published ones."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import landing_data as ld  # noqa: E402


def test_the_committed_landing_data_matches_its_sources():
    committed = json.loads((ROOT / "frontend/public/landing/data.json").read_text())
    assert ld.build(write_frames=False) == committed


def test_the_wrong_driver_totals_are_the_published_ones():
    totals = json.loads((ROOT / "frontend/public/landing/data.json").read_text())["trials"]["totals"]
    assert (totals["right"], totals["none"], totals["wrong"]) == (733, 2461, 6)
    rows = json.loads((ROOT / "frontend/public/landing/data.json").read_text())["trials"]["rows"]
    assert len(rows) == 16 and all(r["right"] + r["none"] + r["wrong"] == 200 for r in rows)
