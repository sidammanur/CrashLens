"""The hero's dashcam picture while dragging (scripts/hero_gap_stills.py): one picture per swept gap, the real footage
frame at the measured gap, Blender stills everywhere else, B's box on every one, and small enough to preload."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend/public"
STILLS = json.loads((PUBLIC / "landing/hero/gap-stills.json").read_text())
SWEEP = json.loads((PUBLIC / "landing/hero/gap-sweep.json").read_text())
DATA = json.loads((PUBLIC / "landing/data.json").read_text())


def test_one_picture_per_swept_gap():
    assert [s["gap_s"] for s in STILLS["steps"]] == [s["gap_s"] for s in SWEEP["steps"]]
    for s in STILLS["steps"]:
        assert (PUBLIC / s["frame"]).is_file(), s["frame"]


def test_the_measured_gap_shows_the_real_frame_as_b_turns_and_only_it_is_not_simulated():
    real = [s for s in STILLS["steps"] if not s["simulated"]]
    assert len(real) == 1 and real[0]["gap_s"] == SWEEP["measured_gap_s"]
    k = min(range(len(DATA["times"])), key=lambda i: abs(DATA["times"][i] - SWEEP["fact_t"]))
    assert real[0]["frame"] == DATA["frames"][k]  # the footage frame "Frame by frame" shows at that moment
    assert STILLS["render_vs_footage_mean_diff"] < 4  # a still with A unmoved matches that frame: no jump beside it


def test_b_has_a_box_on_every_picture_and_it_matches_the_tracked_box_at_the_measured_gap():
    for s in STILLS["steps"]:
        x0, y0, x1, y1 = s["box"]
        assert 0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100, s
    real = next(s for s in STILLS["steps"] if not s["simulated"])
    readings = json.loads((PUBLIC / "samples/left-turn/readings.json").read_text())["frames"]
    tracked = min(readings, key=lambda f: abs(f["t"] - SWEEP["fact_t"]))["b"]
    assert max(abs(a - b * 100) for a, b in zip(real["box"], tracked)) < 1.0  # within 1 % of the frame


def test_a_longer_gap_puts_a_farther_back_so_b_looks_smaller():
    heights = [s["box"][3] - s["box"][1] for s in STILLS["steps"]]
    assert heights == sorted(heights, reverse=True)


def test_the_stills_stay_under_1_5_mb():
    size = sum((PUBLIC / s["frame"]).stat().st_size for s in STILLS["steps"] if s["simulated"])
    assert size < 1.5e6, f"{size / 1e6:.2f} MB"
