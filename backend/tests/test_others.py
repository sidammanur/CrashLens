"""Other road users and sampled paint colour: presentation-only scene outputs for the 3D replay (owner-approved
2026-12-13). Every tracked vehicle or person besides A and B is projected with the same calibration into `others`,
each vehicle gets a sampled body colour (`paint`, None when uncertain), and facts, rules and verdicts never read either:
they are byte-identical with and without them."""

from __future__ import annotations

import json
import math

import cv2
import numpy as np
import pytest

from crashlens.fault.engine import evaluate
from crashlens.fault.rules import load_rules
from crashlens.pipeline import facts as F
from crashlens.pipeline import reconstruct as rc
from crashlens.schemas import CaseMeta, DetFrame, DetObject, Detections, Scene, TrackSummary
from synth_road import Cam, texture, write_frames
from test_reconstruct import CYCLE, LANE, _drive, lane_rect_clicks

RED, BLUE = (40, 40, 200), (200, 80, 30)  # BGR


def _paint(paths, boxes_by_frame):
    """Paint the body of each vehicle in its colour onto the synthetic frames (the road renderer draws no vehicles):
    the central part of the box, where the paint sampler looks (a full flat box hides the road texture the camera's own
    motion is measured from)."""
    for k, path in enumerate(paths):
        img = cv2.imread(str(path))
        for (x1, y1, x2, y2), color in boxes_by_frame.get(k, []):
            w, h = x2 - x1, y2 - y1
            p1 = (int(round(x1 + 0.3 * w)), int(round(y1 + 0.35 * h)))
            p2 = (int(round(x2 - 0.3 * w)), int(round(y2 - 0.35 * h)))
            cv2.rectangle(img, p1, p2, color, -1)
        cv2.imwrite(str(path), img)


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    """A northbound at 14 m/s; B (track 7, red) ahead in A's lane braking; a parked blue car (track 9) one lane to
    the right 25 m ahead; a pedestrian (track 11) on the right shoulder."""
    tmp = tmp_path_factory.mktemp("others")
    cam, tex = Cam(), texture()
    n, fps = 30, 10
    a_poses = _drive(n, 14.0)
    paths = write_frames(tmp, cam, a_poses, tex)
    b = [(LANE / 2, 22.0 + 8.0 * k / fps, math.pi / 2) for k in range(n)]
    parked = (LANE * 1.5, 25.0, math.pi / 2)
    ped = (LANE * 2 + 1.0, 18.0, math.pi / 2)
    frames, painted = [], {}
    for k in range(n):
        objs = []
        for track, cls, (x, y, h), size, height, color in (
            (7, "car", b[k], (4.5, 1.8), 1.5, RED),
            (9, "car", parked, (4.5, 1.8), 1.5, BLUE),
            (11, "person", ped, (0.5, 0.5), 1.75, None),
        ):
            if y - a_poses[k][1] < 6:
                continue
            x1, y1, x2, y2 = cam.bbox(a_poses[k], x, y, h, size=size, height=height)
            if x1 > 2 and x2 < cam.w - 3 and y2 < cam.h_px - 3:
                objs.append(DetObject(track=track, cls=cls, bbox=(x1, y1, x2, y2), conf=0.9))
                if color:
                    painted.setdefault(k, []).append(((x1, y1, x2, y2), color))
        frames.append(DetFrame(i=k, t=k / fps, objects=objs))
    _paint(paths, painted)
    seen = {tr: [f.i for f in frames if any(o.track == tr for o in f.objects)] for tr in (7, 9, 11)}
    dets = Detections(
        evidence_sha256="0" * 64, fps=fps, width=cam.w, height=cam.h_px, model="synthetic", frames=frames,
        tracks=[TrackSummary(track=tr, cls=c, first=seen[tr][0], last=seen[tr][-1], n=len(seen[tr]), mean_conf=0.9)
                for tr, c in ((7, "car"), (9, "car"), (11, "person"))],
    )  # fmt: skip
    box = next(o.bbox for o in dets.frames[seen[7][0]].objects if o.track == 7)
    rec = rc.reconstruct(
        case_id="t", sha="0" * 64, location_type="multilane_road", fps=fps, clip_start_s=0.0, impact_t_clip=2.8,
        frame_paths=paths, dets=dets, points=lane_rect_clicks(cam, a_poses[0]), width_m=LANE, length_m=CYCLE,
        tap=(seen[7][0], (box[0] + box[2]) / 2, (box[1] + box[3]) / 2), left_line="lane",
    )  # fmt: skip
    return rec


def _first(track):
    return next(p for p in track if p["kind"] == "measured")


def test_other_road_users_are_projected_into_the_scene(case):
    others = {o["track_id"]: o for o in case.scene["others"]}
    assert set(others) == {9, 11}  # every tracked road user besides A and B (track 7)
    car, ped = others[9], others[11]
    assert car["cls"] == "car" and car["type"] == "compact_sedan"
    assert ped["cls"] == "person" and ped["type"] == "pedestrian"
    a0 = case.scene["vehicles"][0]["track"][0]
    # the parked car: one lane to the right of A, 25 m ahead of A's start (within the projection's error)
    p = _first(car["track"])
    assert p["x"] - a0["x"] == pytest.approx(LANE, abs=1.0)
    assert p["y"] - a0["y"] == pytest.approx(25.0, abs=3.0)
    assert all(q["kind"] in ("measured", "interpolated") for q in car["track"])
    assert abs(_first(car["track"])["speed"]) < 2.0  # parked


def test_each_vehicle_carries_its_sampled_paint(case):
    b = case.scene["vehicles"][1]
    assert _hue(b["paint"]) == pytest.approx(_hue("#c82828"), abs=20)  # red
    car = next(o for o in case.scene["others"] if o["track_id"] == 9)
    assert _hue(car["paint"]) == pytest.approx(_hue("#1e50c8"), abs=20)  # blue
    assert case.scene["vehicles"][0]["paint"] is None  # the camera car is never in its own video


def test_the_scene_schema_keeps_others_and_paint(case):
    s = Scene.model_validate(case.scene).model_dump()
    assert len(s["others"]) == 2 and s["vehicles"][1]["paint"]


def test_facts_and_verdicts_never_read_others_or_paint(case):
    meta = CaseMeta(case_id="t", evidence_sha256="0" * 64, received_at="2026-12-13T00:00:00Z",
                    location_type="multilane_road")  # fmt: skip
    bare = json.loads(json.dumps(case.scene))
    bare.pop("others")
    for v in bare["vehicles"]:
        v.pop("paint")
    with_, without = (F.extract(s, meta, case.report) for s in (case.scene, bare))
    dump = lambda fs: json.dumps([f.model_dump() for f in fs], sort_keys=True)  # noqa: E731
    assert dump(with_) == dump(without)
    v1, v2 = (evaluate(fs, load_rules(), "A") for fs in (with_, without))
    assert v1.split == v2.split and v1.status == v2.status


def _hue(hexcol: str) -> float:
    rgb = np.array([[[int(hexcol[i : i + 2], 16) for i in (5, 3, 1)]]], np.uint8)  # as BGR
    return float(cv2.cvtColor(rgb, cv2.COLOR_BGR2HSV)[0, 0, 0]) * 2


def test_paint_is_read_through_reflections_and_haze():
    """The left-turn sample's red B: its frames range from deep red (near) to hazy pink (far) as reflections and
    distance lift the other channels; the hue agrees, so the colour is red, not uncertain."""
    frames = {i: np.full((400, 400, 3), bgr, np.uint8) for i, bgr in enumerate(
        [(50, 32, 179), (59, 42, 180), (85, 74, 202), (103, 91, 207), (108, 85, 186), (135, 114, 186), (150, 131, 184),
         (161, 138, 177)])}
    boxes = {i: DetObject(track=1, cls="car", bbox=(50.0, 50.0, 350.0, 350.0 - 25 * i), conf=0.9) for i in frames}
    paint = rc.sample_paint(lambda i: frames.get(i), boxes)
    assert paint is not None and _hue(paint) == pytest.approx(_hue("#b4203a"), abs=15)
    # a grey car under changing light stays grey; a box that swaps between two differently coloured cars is uncertain
    greys = {i: np.full((400, 400, 3), (v, v, v), np.uint8) for i, v in enumerate((120, 130, 140, 125))}
    gboxes = {i: DetObject(track=1, cls="car", bbox=(50.0, 50.0, 350.0, 350.0), conf=0.9) for i in greys}
    assert rc.sample_paint(lambda i: greys.get(i), gboxes) is not None
    mixed = {0: (40, 40, 200), 1: (200, 80, 30), 2: (40, 40, 200), 3: (200, 80, 30)}
    mframes = {i: np.full((400, 400, 3), c, np.uint8) for i, c in mixed.items()}
    assert rc.sample_paint(lambda i: mframes.get(i), gboxes) is None
