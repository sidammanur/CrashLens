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


def _diff(a, b) -> float:
    import numpy as np

    return float(np.abs(a.astype(int) - b.astype(int)).mean())


def test_every_saved_frame_is_the_footage_frame_at_t_plus_the_clip_offset():
    """Scene time t is footage time t + clip_offset_s (0.533 s on the left-turn sample). Each saved frame must be that
    footage frame: closer to it than to the frames on either side, and close in absolute terms (JPEG only)."""
    import cv2

    data = json.loads((ROOT / "frontend/public/landing/data.json").read_text())
    offset = json.loads((ld.SAMPLE / "scene.json").read_text())["clip_offset_s"]
    assert offset > 0.5  # the case this test exists for
    video, fps = ld.footage_frames()
    for t, name in zip(data["times"], data["frames"]):
        saved = cv2.imread(str(ROOT / "frontend/public" / name))
        n = ld.footage_index(t, offset, fps)
        d = {k: _diff(saved, ld.gray(video[n + k])) for k in (-1, 0, 1) if 0 <= n + k < len(video)}
        assert d[0] < 2.0, f"{name} (t {t}) is not footage frame {n}: mean difference {d[0]:.2f}"
        assert all(d[0] < v for k, v in d.items() if k), f"{name} (t {t}) matches a neighbour of frame {n} better: {d}"


def test_the_box_is_hidden_where_b_is_only_assumed():
    data = json.loads((ROOT / "frontend/public/landing/data.json").read_text())
    for p, box in zip(data["paths"], data["boxes"]):
        if p["b_kind"] == "assumed":
            assert box is None, f"a box is drawn at {p['t']} s, where B's position is assumed"
