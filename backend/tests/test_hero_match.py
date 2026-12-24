"""The hero's drawing and its dashcam picture show the same moment: B's true position (the clip's truth.json, which
the drawing uses through data.json's true_paths), projected through the clip's dashcam, lands inside B's box in the
picture. Checked on the real footage frames during playback and on every drag step's picture."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import eval_samples as es  # noqa: E402
import hero_gap_stills as hg  # noqa: E402
import landing_data as ld  # noqa: E402

from crashlens.samples import source  # noqa: E402

PUBLIC = ROOT / "frontend/public"
DATA = json.loads((PUBLIC / "landing/data.json").read_text())
STILLS = json.loads((PUBLIC / "landing/hero/gap-stills.json").read_text())
SWEEP = json.loads((PUBLIC / "landing/hero/gap-sweep.json").read_text())
TRUTH = json.loads((ROOT / "samples" / source("left-turn") / "truth.json").read_text())
OFFSET = json.loads((ld.SAMPLE / "scene.json").read_text())["clip_offset_s"] - TRUTH.get("clip_offset_s", 0.0)
TRACK = {v["id"]: v["track"] for v in TRUTH["vehicles"]}


def b_in_picture(t: float, a_shift=(0.0, 0.0)) -> tuple[float, float]:
    """B's centre (mid-height) at scene time t, in % of the picture, from A's true dashcam (moved by a_shift)."""
    a, b = ld.interp(TRACK["A"], t + OFFSET), ld.interp(TRACK["B"], t + OFFSET)
    h = a["heading"]
    ax, ay = a["x"] + a_shift[0], a["y"] + a_shift[1]
    cam = np.array([ax + es.MOUNT[0] * math.cos(h), ay + es.MOUNT[0] * math.sin(h), es.MOUNT[2]])
    u, v = es.project(np.array([b["x"], b["y"], es.BOX_CENTRE_Z]), cam, h)
    return 100 * u / es.WIDTH, 100 * v / es.HEIGHT


def inside(p, box, margin=0.3) -> bool:
    x0, y0, x1, y1 = box
    return x0 - margin <= p[0] <= x1 + margin and y0 - margin <= p[1] <= y1 + margin


def test_the_drawing_uses_the_true_paths_at_the_frames_times():
    assert [q["t"] for q in DATA["true_paths"]] == DATA["times"]
    for q in DATA["true_paths"]:
        b = ld.interp(TRACK["B"], q["t"] + OFFSET)
        assert q["b"] == list(ld.to_svg(b["x"], b["y"]))


@pytest.mark.parametrize("t", [2.0, 3.0, 3.4, 4.0, 4.5, 4.8])
def test_during_playback_b_true_position_is_inside_its_box_in_the_frame(t):
    i = DATA["times"].index(t)
    box = DATA["boxes"][i]
    assert box is not None, f"no box at {t} s"
    p = b_in_picture(t)
    assert inside(p, box), f"{t} s: B projects to {p[0]:.1f}, {p[1]:.1f} %, box {box}"


def test_at_every_drag_step_b_true_position_is_inside_its_box():
    shifts = {s["gap_s"]: s["shift_m"] for s in hg.plan()["steps"]}
    for step in STILLS["steps"]:
        shift = (0.0, 0.0) if not step["simulated"] else shifts[step["gap_s"]]
        p = b_in_picture(SWEEP["fact_t"], shift)
        where = f"B projects to {p[0]:.1f}, {p[1]:.1f} %, box {step['box']}"
        assert inside(p, step["box"]), f"gap {step['gap_s']} s: {where}"
