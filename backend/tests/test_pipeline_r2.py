"""Perception helpers, fact extraction and the calibration API (Slices R2-R4)."""

import json
import math
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from crashlens.api import app
from crashlens.fault.engine import evaluate
from crashlens.fault.rules import load_rules
from crashlens.pipeline import facts as facts_stage
from crashlens.pipeline import perception as pc
from crashlens.schemas import CaseMeta, DetObject
from synth import make_video

client = TestClient(app)
SAMPLES = Path(__file__).resolve().parents[2] / "samples"


# ---------------------------------------------------------------- traffic-light colour
def _head(lit_row: int, bgr_core=(235, 255, 235), bgr_halo=(40, 200, 60)) -> np.ndarray:
    """A 12x30 signal head with one lamp lit: blown-out core + coloured halo, as cameras record LEDs."""
    img = np.full((30, 12, 3), 25, np.uint8)
    cy = 5 + 10 * lit_row
    cv2.circle(img, (6, cy), 4, bgr_halo, -1)
    cv2.circle(img, (6, cy), 2, bgr_core, -1)
    return img


def test_light_state_reads_blown_out_lamps_by_tint():
    assert pc.light_state(_head(2)) == "green"
    assert pc.light_state(_head(0, bgr_core=(230, 235, 255), bgr_halo=(30, 30, 220))) == "red"
    assert pc.light_state(_head(1, bgr_core=(220, 250, 255), bgr_halo=(20, 190, 230))) == "yellow"


def test_light_state_falls_back_to_lamp_position_and_unknown_when_dark():
    white = (250, 250, 250)
    assert pc.light_state(_head(0, bgr_core=white, bgr_halo=white)) == "red"  # top lamp, no tint
    assert pc.light_state(_head(2, bgr_core=white, bgr_halo=white)) == "green"
    assert pc.light_state(np.full((30, 12, 3), 25, np.uint8)) == "unknown"
    assert pc.light_state(np.zeros((0, 0, 3), np.uint8)) == "unknown"


def test_majority_smooths_flicker():
    assert pc.majority(["green", "unknown", "red", "green", "green"])[2] == "green"
    assert pc.majority(["unknown"] * 3) == ["unknown"] * 3


# ---------------------------------------------------------------- tracks
def _o(track, x, cls="car", w=40):
    return DetObject(track=track, cls=cls, bbox=(x, 100, x + w, 140), conf=0.8)


def test_clean_tracks_attaches_untracked_boxes_and_drops_flicker():
    frames = [[_o(1, 100 + 10 * i)] for i in range(6)]  # a 6-frame track
    frames += [[_o(-1, 160 + 10 * i)] for i in range(3)]  # the tracker lost it: untracked continuation
    frames[0].append(_o(9, 600))  # 2-frame flicker elsewhere
    frames[1].append(_o(9, 605))
    out = pc.clean_tracks(frames, 1280)
    ids = [o.track for f in out for o in f]
    assert ids.count(1) == 9 and 9 not in ids


def test_clean_tracks_merges_interleaved_ids_on_one_car():
    frames = [[_o(1 if i % 4 < 2 else 2, 100 + 8 * i)] for i in range(12)]
    out = pc.clean_tracks(frames, 1280)
    assert {o.track for f in out for o in f} == {1}
    assert pc.summarize(out)[0].n == 12


# ---------------------------------------------------------------- facts -> rules on the ground-truth scenes
@pytest.mark.parametrize(
    "name,expect_rule,charged",
    [
        ("left-turn", "left_turn_yield", "B"),
        ("red-light", "red_light", "B"),
        ("rear-end", "follow_too_close", "A"),
    ],
)
def test_facts_from_ground_truth_fire_the_right_statute(name, expect_rule, charged, well_calibrated):
    path = SAMPLES / name / "truth.json"
    if not path.is_file():
        pytest.skip("samples not generated")
    truth = json.loads(path.read_text())
    meta = CaseMeta(
        case_id=name,
        evidence_sha256="0" * 64,
        received_at="2026-11-21T00:00:00Z",
        location_type=truth["meta"]["location_type"],
        posted_limit_mph=truth["meta"]["posted_limit_mph"],
    )
    scene = {k: v for k, v in truth.items() if k != "meta"}
    facts = facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})
    res = evaluate(facts, load_rules(), "A")
    fired = {(r.rule_id, r.charges) for r in res.fired_rules}
    assert (expect_rule, charged) in fired, fired
    assert res.split is not None and getattr(res.split, charged) > 0.5


def test_stop_distance_physics():
    # 20 m/s, dry: 20*1.5 + 400/(2*0.7*9.81) = 30 + 29.1
    assert facts_stage.stop_distance(20.0, "dry") == pytest.approx(59.1, abs=0.1)
    assert facts_stage.stop_distance(20.0, "wet") > facts_stage.stop_distance(20.0, "dry")


# ---------------------------------------------------------------- calibration API
@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "crash.mp4")


def _ready_case(clip) -> str:
    r = client.post(
        "/cases",
        data={"location_type": "intersection_signal"},
        files={"video": ("c.mp4", clip.read_bytes(), "video/mp4")},
    )
    case = r.json()["case_id"]
    assert client.post(f"/cases/{case}/impact", json={"t": 5.0}).status_code == 200
    assert client.get(f"/cases/{case}/status").json()["stage"] == "awaiting_calibration"
    return case


GOOD = {"points": [[60, 230], [260, 230], [200, 150], [120, 150]], "width_m": 3.66, "length_m": 12.19}


def test_calibration_rejected_before_detection_and_with_bad_points(clip):
    r = client.post(
        "/cases",
        data={"location_type": "intersection_signal"},
        files={"video": ("c.mp4", clip.read_bytes(), "video/mp4")},
    )
    case = r.json()["case_id"]
    assert client.post(f"/cases/{case}/calibration", json=GOOD).status_code == 409  # still awaiting impact
    case = _ready_case(clip)
    bad_order = {**GOOD, "points": [[60, 230], [200, 150], [260, 230], [120, 150]]}
    assert client.post(f"/cases/{case}/calibration", json=bad_order).status_code == 422
    outside = {**GOOD, "points": [[60, 230], [9999, 230], [200, 150], [120, 150]]}
    assert client.post(f"/cases/{case}/calibration", json=outside).status_code == 422
    assert client.post(f"/cases/{case}/calibration", json={**GOOD, "width_m": 0.2}).status_code == 422
    tap = {**GOOD, "other": {"frame": 999, "u": 10, "v": 10}}
    assert client.post(f"/cases/{case}/calibration", json=tap).status_code == 422


def test_calibration_without_other_vehicle_fails_cleanly_and_can_be_retried(clip):
    case = _ready_case(clip)
    assert client.get(f"/cases/{case}/detections").json()["tracks"] == []
    r = client.post(f"/cases/{case}/calibration", json=GOOD)
    assert r.status_code == 200 and r.json()["stage"] == "reconstructing"
    st = client.get(f"/cases/{case}/status").json()
    assert st["stage"] == "failed" and "No other vehicle" in st["message"]
    saved = client.get(f"/cases/{case}/calibration").json()
    assert saved["points"] == GOOD["points"] and len(saved["homography"]) == 3
    assert client.post(f"/cases/{case}/calibration", json=GOOD).status_code == 200  # retry allowed from failed


def test_reconfirming_impact_clears_derived_outputs(clip):
    case = _ready_case(clip)
    client.post(f"/cases/{case}/calibration", json=GOOD)
    assert client.get(f"/cases/{case}/calibration").status_code == 200
    assert client.post(f"/cases/{case}/impact", json={"t": 4.0}).status_code == 200
    assert client.get(f"/cases/{case}/calibration").json() is None  # cleared: none yet (a normal answer)
    assert client.get(f"/cases/{case}/detections").status_code == 200  # re-detected on the new frames


def test_render_progress_parses_blender_4_and_5_frame_lines():
    from crashlens import render

    assert render.FRAME_RE.search("Fra:12 Mem:80.1M | Time:00:01.2").group(1) == "12"
    assert render.FRAME_RE.search("00:04.600  render           | Video append frame 37").group(1) == "37"
    assert render.FRAME_RE.search("00:05.555  render | Saved: '/tmp/x.png'") is None


def _straight_scene(a_drift_x: float) -> dict:
    """A northbound (drifting left by a_drift_x by impact), B southbound in the other half: no one turns."""
    tr_a, tr_b = [], []
    for k in range(61):
        t = k / 10
        frac = min(1.0, t / 5.0)
        tr_a.append(
            {
                "t": t,
                "x": 1.83 - a_drift_x * frac,
                "y": -60 + 12 * t,
                "heading": math.pi / 2 + 0.3 * frac,
                "speed": 12.0,
                "sigma": 0.2,
            }
        )
        tr_b.append({"t": t, "x": -1.83, "y": 40 - 8 * t, "heading": -math.pi / 2, "speed": 8.0, "sigma": 0.2})
    return {
        "case_id": "x",
        "evidence_sha256": "0" * 64,
        "fps": 10,
        "duration_s": 6.0,
        "clip_offset_s": 0.0,
        "road": {
            "template": "intersection_signal_4way",
            "lanes_per_dir": 1,
            "lane_width_m": 3.66,
            "stop_line_offset_m": 7.5,
        },
        "signals": [],
        "vehicles": [
            {"id": "A", "type": "car", "size": [4.5, 1.8], "color": "#000", "track": tr_a},
            {"id": "B", "type": "car", "size": [4.5, 1.8], "color": "#000", "track": tr_b},
        ],
        "impact": {
            "t": 5.0,
            "pos": [0.0, 0.0],
            "type": "angle",
            "closing_speed": 10.0,
            "contact": {"A": "front", "B": "front"},
        },
    }


def test_drifting_within_own_half_is_not_a_left_turn_but_crossing_the_centre_is(well_calibrated):
    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-21T00:00:00Z", location_type="intersection_signal"
    )
    within = facts_stage.extract(_straight_scene(1.5), meta, {"confidence": 0.8})
    assert not any(f.type == "turning_left" for f in within)
    across = facts_stage.extract(_straight_scene(3.5), meta, {"confidence": 0.8})
    assert any(f.type == "turning_left" and f.actor == "A" for f in across)


def test_stage_timings_are_recorded(tmp_path):
    import json

    from crashlens.pipeline.run import timed

    with timed(tmp_path, "detect_track"):
        pass
    with timed(tmp_path, "reconstruct"):
        pass
    data = json.loads((tmp_path / "timings.json").read_text())
    assert set(data["stages"]) == {"detect_track", "reconstruct"}
    assert all(v >= 0 for v in data["stages"].values())
    assert data["machine"]["python"]


def test_memory_frames_feed_the_detector_decoded_arrays(clip, monkeypatch):
    """(a) CRASHLENS_FRAMES=memory: detection gets the decoded frames, not JPEG paths; JPEGs still exist for the UI."""
    seen = []

    def recording_detector(sources):
        for s in sources:
            seen.append(type(s).__name__)
            yield []

    monkeypatch.setenv("CRASHLENS_FRAMES", "memory")
    monkeypatch.setattr(pc, "DETECTOR", recording_detector)
    case = _ready_case(clip)
    frames = client.get(f"/cases/{case}/frames-info").json()
    assert seen and set(seen) == {"ndarray"} and len(seen) == len(frames["frames"])
    assert client.get(f"/cases/{case}/frames/0").status_code == 200


def test_device_switch(monkeypatch):
    """(b) CRASHLENS_DEVICE: auto picks MPS only when it exists; explicit values are honoured; typos are rejected."""
    import torch

    from crashlens import perf

    monkeypatch.delenv("CRASHLENS_DEVICE", raising=False)
    assert perf.device() == ("mps" if torch.backends.mps.is_available() else "cpu")
    monkeypatch.setenv("CRASHLENS_DEVICE", "cpu")
    assert perf.device() == "cpu"
    monkeypatch.setenv("CRASHLENS_DEVICE", "cuda0")
    with pytest.raises(ValueError):
        perf.device()


def test_batched_single_pass_tracks_one_car_across_batches():
    """(c) One YOLO pass per frame in batches of N; the same boxes feed ByteTrack, so a car keeps one id."""
    from types import SimpleNamespace

    import torch
    from ultralytics.engine.results import Boxes

    calls = []

    class FakeModel:
        def predict(self, srcs, batch, **_):
            calls.append(len(srcs))
            out = []
            for s in srcs:
                x = 100 + 20 * int(s)  # the car moves right 20 px per frame (sources arrive as path strings)
                b = Boxes(torch.tensor([[x, 300.0, x + 120, 380.0, 0.9, 2.0]]), orig_shape=(720, 1280))
                out.append(SimpleNamespace(boxes=b, orig_img=np.zeros((720, 1280, 3), np.uint8)))
            return out

    frames = list(range(5))
    out = list(pc._batched_single_pass(FakeModel(), frames, {}, batch=2))
    assert calls == [2, 2, 1]
    assert len(out) == 5 and all(len(objs) == 1 for objs in out)
    ids = {objs[0][0] for objs in out}
    assert len(ids) == 1 and None not in ids
    assert out[0][0][1] == "car"


def test_coreml_switch_values_and_missing_model(monkeypatch, tmp_path):
    """(d) CRASHLENS_COREML: off by default, only cpu/gpu/ane accepted, and a clear error when not exported."""
    from crashlens import perf

    monkeypatch.delenv("CRASHLENS_COREML", raising=False)
    assert perf.coreml_unit() is None
    monkeypatch.setenv("CRASHLENS_COREML", "ane")
    assert perf.coreml_unit() == "ane"
    monkeypatch.setenv("CRASHLENS_COREML", "npu")
    with pytest.raises(ValueError):
        perf.coreml_unit()
    pytest.importorskip("coremltools")
    monkeypatch.setattr(pc, "MODELS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="coreml-export"):
        pc._coreml_model("ane")


def test_pipelined_extraction_and_detection(clip, monkeypatch):
    """(g) CRASHLENS_PIPELINE=1: detection consumes decoded frames while extraction runs; same end state as serial."""
    seen = []

    def recording_detector(sources):
        for s in sources:
            seen.append(type(s).__name__)
            yield []

    monkeypatch.setenv("CRASHLENS_PIPELINE", "1")
    monkeypatch.setattr(pc, "DETECTOR", recording_detector)
    case = _ready_case(clip)  # asserts the case ends in awaiting_calibration
    frames = client.get(f"/cases/{case}/frames-info").json()
    dets = client.get(f"/cases/{case}/detections").json()
    assert len(seen) == len(frames["frames"]) == len(dets["frames"]) and set(seen) == {"ndarray"}
    assert client.post(f"/cases/{case}/calibration", json=GOOD).status_code in (200, 202, 422)


# ---------------------------------------------------------------- left of the centre line (§ 545.051)
def _two_way_scene(b_x) -> dict:
    """Straight two-way road, centre line at x = 0 (user-confirmed). A northbound in its lane at x = +1.83; B
    southbound, lateral position b_x(t). Impact at t = 5 s where they meet."""
    tr_a, tr_b = [], []
    for k in range(61):
        t = k / 10
        tr_a.append({"t": t, "x": 1.83, "y": -60 + 12 * t, "heading": math.pi / 2, "speed": 12.0, "sigma": 0.2})
        x = b_x(t)
        dx = b_x(t + 0.05) - b_x(t - 0.05)
        tr_b.append(
            {
                "t": t,
                "x": x,
                "y": 60 - 12 * t,
                "heading": math.atan2(-1.2, dx) if dx else -math.pi / 2,
                "speed": 12.0,
                "sigma": 0.25,
            }
        )
    return {
        "case_id": "x",
        "evidence_sha256": "0" * 64,
        "fps": 10,
        "duration_s": 6.0,
        "clip_offset_s": 0.0,
        "road": {
            "template": "straight_multilane",
            "lanes_per_dir": 1,
            "lane_width_m": 3.66,
            "stop_line_offset_m": 7.5,
            "centre_line_x": 0.0,
        },
        "signals": [],
        "vehicles": [
            {"id": "A", "type": "car", "size": [4.5, 1.8], "color": "#000", "track": tr_a},
            {"id": "B", "type": "car", "size": [4.5, 1.8], "color": "#000", "track": tr_b},
        ],
        "impact": {
            "t": 5.0,
            "pos": [1.0, 0.0],
            "type": "sideswipe",
            "closing_speed": 24.0,
            "contact": {"A": "left_side", "B": "left_side"},
        },
    }


def _verdict(scene, disputes=()):
    from crashlens.disputes import replay
    from crashlens.fault.engine import evaluate
    from crashlens.fault.rules import load_rules

    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-29T00:00:00Z", location_type="multilane_road"
    )
    facts = facts_stage.extract(scene, meta, {"confidence": 0.8})
    eff, _ = replay(facts, list(disputes))
    return facts, evaluate(eff, load_rules(), "A")


def _drift(t0, t1, x0, x1):
    return lambda t: x0 + (x1 - x0) * min(1.0, max(0.0, (t - t0) / (t1 - t0)))


def test_crossing_the_centre_line_into_oncoming_traffic_charges_that_driver(well_calibrated):
    facts, v = _verdict(_two_way_scene(_drift(3.0, 4.8, -1.83, 1.2)))
    b = next(f for f in facts if f.type == "left_of_center" and f.actor == "B")
    a = next(f for f in facts if f.type == "left_of_center" and f.actor == "A")
    assert b.value["over_at_impact"] and b.value["over_at_impact_m"] > 1.5 and b.value["over_duration_s"] > 0.5
    assert not a.value["over_at_impact"] and a.value["max_over_m"] < 0
    fired = {(r.rule_id, r.charges) for r in v.fired_rules}
    assert ("left_of_center", "B") in fired and ("left_of_center", "A") not in fired
    assert v.split is not None and v.split.B > 0.5


def test_a_completed_pass_is_recorded_but_not_charged():
    # B pulls out to pass between 1 s and 2.5 s, is back in its own half from 3.5 s; impact at 5 s
    b_x = lambda t: _drift(1.0, 1.8, -1.83, 1.0)(t) if t < 2.5 else _drift(2.5, 3.5, 1.0, -1.83)(t)  # noqa: E731
    facts, v = _verdict(_two_way_scene(b_x))
    b = next(f for f in facts if f.type == "left_of_center" and f.actor == "B")
    assert b.value["max_over_m"] > 1.5 and not b.value["over_at_impact"]
    assert ("left_of_center", "B") not in {(r.rule_id, r.charges) for r in v.fired_rules}


def test_an_obstruction_claim_lowers_the_charge_but_never_moves_fault_to_the_other_driver(well_calibrated):
    from crashlens.disputes import Dispute

    scene = _two_way_scene(_drift(3.0, 4.8, -1.83, 1.2))
    facts, plain = _verdict(scene)
    b = next(f for f in facts if f.type == "left_of_center" and f.actor == "B")
    claim = Dispute(fact_id=b.id, new_value={"exception": "obstruction (§ 545.051(a)(2))"}, evidence_type="witness")
    _, claimed = _verdict(scene, [claim])
    hit = lambda v: next(r for r in v.fired_rules if r.rule_id == "left_of_center" and r.charges == "B")  # noqa: E731
    assert hit(claimed).contribution < hit(plain).contribution  # the exception lowers confidence ...
    assert (
        hit(claimed).contribution > 0.5 * hit(plain).contribution
    )  # ... at most by half: § 545.051(a)(2) still requires yielding
    assert claimed.split is None or claimed.split.A < 0.5  # and never shifts the fault onto A


def test_an_exception_claim_must_name_one_of_the_facts_listed_exceptions():
    import pytest as _pt

    from crashlens.disputes import DisputeInvalid, validate

    facts, _ = _verdict(_two_way_scene(_drift(3.0, 4.8, -1.83, 1.2)))
    b = next(f for f in facts if f.type == "left_of_center" and f.actor == "B")
    validate(b, b, {"exception": "obstruction (§ 545.051(a)(2))"})
    with _pt.raises(DisputeInvalid, match="exception must be one of"):
        validate(b, b, {"exception": "it was raining"})


def test_calibration_check_reports_each_corner_and_shape_problems_without_saving(clip):
    case = _ready_case(clip)
    r = client.post(f"/cases/{case}/calibration/check", json=GOOD)
    assert r.status_code == 200
    body = r.json()
    assert [c["corner"] for c in body["corners"]] == ["near-left", "near-right", "far-right", "far-left"]
    assert all("snapped" in c and "reason" in c for c in body["corners"]) and body["problems"] == []
    flipped = {**GOOD, "points": [[200, 150], [120, 150], [60, 230], [260, 230]]}
    assert client.post(f"/cases/{case}/calibration/check", json=flipped).json()["problems"]
    assert client.get(f"/cases/{case}/calibration").json() is None  # nothing saved


def test_no_posted_limit_means_no_speeding_fact_is_invented():
    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-29T00:00:00Z", location_type="multilane_road"
    )
    facts = facts_stage.extract(_two_way_scene(lambda t: -1.83), meta, {"confidence": 0.8})
    assert not [f for f in facts if f.type == "speed_over_limit"]
    facts = facts_stage.extract(
        _two_way_scene(lambda t: -1.83),
        meta,
        {"confidence": 0.8},
        overlay={"available": True, "limit_mph": None, "samples": []},
    )
    assert not [f for f in facts if f.type == "speed_over_limit"]


def test_facts_never_use_assumed_samples():
    scene = _two_way_scene(_drift(3.0, 4.8, -1.83, 1.2))
    for p in scene["vehicles"][1]["track"]:  # B measured only until 4.0 s; after that the track is assumed
        p["kind"] = "measured" if p["t"] <= 4.0 + 1e-9 else "assumed"
    for p in scene["vehicles"][0]["track"]:
        p["kind"] = "measured"
    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-29T00:00:00Z", location_type="multilane_road"
    )
    facts = facts_stage.extract(scene, meta, {"confidence": 0.8})
    b = next((f for f in facts if f.type == "left_of_center" and f.actor == "B"), None)
    # the last measurement is 1 s before the impact: no claim about where B was at the impact
    assert b is None or not b.value["over_at_impact"]
    for f in facts:
        kinds = f.evidence.get("samples")
        assert kinds is None or kinds.get("assumed", 0) == 0, (f.type, kinds)


def test_a_long_fact_window_is_checked_to_its_end_not_just_its_first_frames():
    # evidence "frames" is capped at 12 for display; the measured-only check must use the fact's whole window
    from crashlens.schemas import Fact

    scene = _two_way_scene(_drift(3.0, 4.8, -1.83, 1.2))
    for v in scene["vehicles"]:
        for p in v["track"]:
            p["kind"] = "assumed" if 2.5 < p["t"] < 3.5 else "measured"
    tr = facts_stage.Tracks(scene)
    f = Fact(
        id="F1",
        actor="B",
        type="turning_left",
        t=1.0,
        value={},
        confidence=0.8,
        source="video",
        evidence={**tr.span(0.5, 3.6), "method": "test"},
    )
    assert len(f.evidence["frames"]) == 12 and f.evidence["window_s"] == [0.5, 3.6]
    assert facts_stage.only_measured([f], tr) == []


def _late_turner(cross_after_last_measurement: bool) -> dict:
    """Intersection; A northbound at x = +1.83 measured throughout. B southbound, unseen until 2.7 s (assumed, lane
    prior), then measured veering left; measured until 4.9 s, impact 5.0 s. Either B's measured part crosses the
    centre line (x = 0), or only the unmeasured last 0.1 s does."""
    sc = _two_way_scene(lambda t: -1.83)
    sc["road"]["template"] = "intersection_signal_4way"
    end_x = -0.6 if cross_after_last_measurement else 0.6
    for p in sc["vehicles"][1]["track"]:
        t = p["t"]
        if t < 2.7 - 1e-9:
            p.update(x=-1.83, heading=-math.pi / 2, kind="assumed")
        else:
            k = min(1.0, (t - 2.7) / (4.9 - 2.7))
            p.update(
                x=-1.83 + (end_x + 1.83) * k,
                heading=-math.pi / 2 + math.radians(30) * k,
                kind="measured" if t <= 4.9 + 1e-9 else "assumed",
            )
            if t > 4.9 + 1e-9:
                p.update(x=1.2, heading=-math.pi / 2 + math.radians(40))  # a forward prediction across the line
    for p in sc["vehicles"][0]["track"]:
        p["kind"] = "measured"
    return sc


def test_a_left_turn_is_judged_on_measured_samples_only(well_calibrated):
    lw = 3.66
    seen = facts_stage.Tracks(_late_turner(cross_after_last_measurement=False))
    turn = facts_stage.left_turn(seen, "B", "A", lw)
    assert turn is not None and 25 <= turn[0] <= 35 and turn[1] >= 2.7  # from its first measured sample
    unseen = facts_stage.Tracks(_late_turner(cross_after_last_measurement=True))
    assert facts_stage.left_turn(unseen, "B", "A", lw) is None  # only the prediction crosses the centre line


def _footprint_turner(end_x: float, sigma: float, last_measured: float = 4.9) -> dict:
    """Intersection; A northbound at x = +1.83. B southbound from x = -2.76 (its own half), measured from 2.7 s to
    4.9 s while veering 28 deg left, its centre ending at end_x (short of the centre line x = 0 when negative);
    impact 5.0 s. B's lateral sigma is `sigma`; samples after `last_measured` are assumed (a prediction)."""
    sc = _two_way_scene(lambda t: -2.76)
    sc["road"]["template"] = "intersection_signal_4way"
    for p in sc["vehicles"][1]["track"]:
        t = p["t"]
        k = min(1.0, max(0.0, (t - 2.7) / (4.9 - 2.7)))
        p.update(
            x=-2.76 + (end_x + 2.76) * k**2,
            heading=-math.pi / 2 + math.radians(28) * k,
            sigma=sigma,
            kind="measured" if 2.7 - 1e-9 <= t <= last_measured + 1e-9 else "assumed",
        )
    for p in sc["vehicles"][0]["track"]:
        p["kind"] = "measured"
    return sc


def test_a_left_turn_counts_once_the_measured_footprint_crosses_the_centre_line_by_one_sigma(well_calibrated):
    """User decision (2026-12-10): crossing means any part of the vehicle, as in the centre-line rule, by more than
    its lateral uncertainty, on measured samples only."""
    lw = 3.66
    # centre 0.39 m short of the line; footprint reaches ~1.45 m past it with sigma 0.23 m -> a left turn
    over = facts_stage.left_turn(facts_stage.Tracks(_footprint_turner(-0.39, 0.23)), "B", "A", lw)
    assert over is not None and 25 <= over[0] <= 30
    # same geometry, but the position is so uncertain the footprint isn't past the line by 1 sigma -> not a turn
    assert facts_stage.left_turn(facts_stage.Tracks(_footprint_turner(-0.39, 2.0)), "B", "A", lw) is None
    # measured only to 4.3 s (footprint still in its own half), 0.7 s before the impact: the predicted crossing
    # after that doesn't count
    assert (
        facts_stage.left_turn(facts_stage.Tracks(_footprint_turner(-0.39, 0.23, last_measured=4.3)), "B", "A", lw)
        is None
    )


def _truck_detections(case: str, cls_seq: list[str]) -> None:
    """Overwrite the case's detections: one vehicle (track 4) with tall boxes (h/w 1.35, a box truck from behind),
    whose class flips mid-track as listed (car -> truck: still one vehicle)."""
    from crashlens import store
    from crashlens.schemas import DetFrame, Detections, TrackSummary

    d = store.DATA_DIR / "cases" / case
    old = Detections.model_validate_json((d / "detections.json").read_text())
    frames = []
    for i, f in enumerate(old.frames):
        objs = []
        if i < len(cls_seq):
            w = 40 + 2 * i
            objs.append(DetObject(track=4, cls=cls_seq[i], bbox=(100, 100, 100 + w, 100 + 1.35 * w), conf=0.8))
        frames.append(DetFrame(i=f.i, t=f.t, objects=objs))
    n = min(len(cls_seq), len(frames))
    dets = old.model_copy(
        update={
            "frames": frames,
            "tracks": [TrackSummary(track=4, cls="truck", first=0, last=n - 1, n=n, mean_conf=0.8)],
        }
    )
    (d / "detections.json").write_text(dets.model_dump_json())


def test_the_tap_screen_suggests_bs_type_from_its_class_and_box_shape(clip):
    case = _ready_case(clip)
    _truck_detections(case, ["car"] * 3 + ["truck"] * 9)  # a class change mid-track: one vehicle, majority truck
    r = client.get(f"/cases/{case}/other-type", params={"frame": 5, "u": 120, "v": 130})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["type"] == "box_truck" and body["cls"] == "truck" and body["boxes"] == 12
    assert "'truck'" in body["why"]


def test_calibration_stores_bs_type_and_whether_the_user_confirmed_it(clip):
    case = _ready_case(clip)
    body = {
        **GOOD,
        "other": {"frame": 5, "u": 120, "v": 130},
        "other_type": "semi_trailer",
        "other_type_source": "user",
    }
    assert client.post(f"/cases/{case}/calibration", json=body).status_code == 200
    cal = client.get(f"/cases/{case}/calibration").json()
    assert cal["other_type"] == "semi_trailer" and cal["other_type_source"] == "user"
    bad = {**GOOD, "other": {"frame": 5, "u": 120, "v": 130}, "other_type": "tank", "other_type_source": "user"}
    assert client.post(f"/cases/{case}/calibration", json=bad).status_code == 422


# ---------------------------------------------------------------- braking by vehicle type
def test_stop_distance_uses_the_vehicles_braking_capped_by_the_road():
    v = 20.0
    car = facts_stage.stop_distance(v, "dry")  # unchanged default: 0.7 g
    assert car == pytest.approx(59.1, abs=0.1)
    semi = facts_stage.stop_distance(v, "dry", decel_g=0.48)
    assert semi == pytest.approx(20 * 1.5 + 400 / (2 * 0.48 * 9.81), abs=0.1) and semi > car
    # on a wet road the friction (0.4) caps even a car that could brake at 0.8 g
    assert facts_stage.stop_distance(v, "wet", decel_g=0.8) == pytest.approx(facts_stage.stop_distance(v, "wet"))


def _following(b_type: str, gap_m: float) -> dict:
    """Straight road, 300 m before any stop line; B ahead stops suddenly at 3.0 s; A behind at 20 m/s. A's type is
    b_type (the driver judged). The hazard is then judged from 2.5 s before the impact (no stop line, no detected
    braking onset); the larger gap_m, the farther A's nose is from the impact point at that time."""
    from crashlens import vehicles

    tr_a, tr_b = [], []
    for k in range(61):
        t = k / 10
        tr_a.append(
            {
                "t": t,
                "x": 1.83,
                "y": -400 + 20 * min(t, 5.0),
                "heading": math.pi / 2,
                "speed": 20.0 if t < 5 else 0.0,
                "sigma": 0.2,
                "kind": "measured",
            }
        )
        tr_b.append(
            {
                "t": t,
                "x": 1.83,
                "y": -400 + gap_m + 20 * min(t, 3.0),
                "heading": math.pi / 2,
                "speed": 20.0 if t < 3 else 0.0,
                "sigma": 0.2,
                "kind": "measured",
            }
        )
    size = list(vehicles.size(b_type))
    return {
        "case_id": "x",
        "evidence_sha256": "0" * 64,
        "fps": 10,
        "duration_s": 6.0,
        "clip_offset_s": 0.0,
        "road": {"template": "straight_multilane", "lanes_per_dir": 1, "lane_width_m": 3.66, "stop_line_offset_m": 7.5},
        "signals": [],
        "vehicles": [
            {"id": "A", "type": b_type, "size": size, "color": "#000", "track": tr_a},
            {"id": "B", "type": "compact_sedan", "size": [4.5, 1.8], "color": "#000", "track": tr_b},
        ],
        "impact": {
            "t": 5.0,
            "pos": [1.83, gap_m - 342.25],
            "type": "rear_end",
            "closing_speed": 20.0,
            "contact": {"A": "front", "B": "rear"},
        },
    }  # B's rear bumper once stopped


def test_could_avoid_uses_the_drivers_braking_range_and_widens_its_uncertainty():
    meta = CaseMeta(
        case_id="x",
        evidence_sha256="0" * 64,
        received_at="2026-11-21T00:00:00Z",
        location_type="multilane_road",
        surface="dry",
    )

    def get(sc):
        return next(
            f for f in facts_stage.extract(sc, meta, {"confidence": 0.85}) if f.type == "could_avoid" and f.actor == "A"
        )

    car, semi = get(_following("compact_sedan", 30.0)), get(_following("semi_trailer", 30.0))
    assert semi.value["stop_distance_m"] > car.value["stop_distance_m"]
    lo, hi = semi.value["stop_distance_range_m"]
    assert (
        lo < semi.value["stop_distance_m"] < hi
        and hi - lo > car.value["stop_distance_range_m"][1] - car.value["stop_distance_range_m"][0]
    )
    assert semi.value["brake_decel_g"] == [0.35, 0.6, 0.48] and "semi" in semi.evidence["method"].lower()


def test_a_could_avoid_answer_that_flips_inside_the_braking_range_loses_confidence():
    meta = CaseMeta(
        case_id="x",
        evidence_sha256="0" * 64,
        received_at="2026-11-21T00:00:00Z",
        location_type="multilane_road",
        surface="dry",
    )

    def fact(gap):
        return next(
            x
            for x in facts_stage.extract(_following("semi_trailer", gap), meta, {"confidence": 0.85})
            if x.type == "could_avoid" and x.actor == "A"
        )

    # semi at 20 m/s: stops in 64-88 m (0.6-0.35 g), typically 72.5 m (0.48 g)
    short, inside, long_ = fact(30.0), fact(70.0), fact(110.0)  # measured gaps 27.2, 67.2 and 107.2 m
    lo, hi = inside.value["stop_distance_range_m"]
    assert short.value["gap_m"] < lo < inside.value["gap_m"] < hi < long_.value["gap_m"]
    assert [f.value["within_braking_uncertainty"] for f in (short, inside, long_)] == [False, True, False]
    # 67.2 m: short of the typical 72.5 m, but enough at 0.6 g (64 m): the answer rests on the braking assumption
    assert inside.value["could_avoid"] is False
    assert short.value["could_avoid"] is False and long_.value["could_avoid"] is True
    assert inside.confidence < short.confidence and inside.confidence < long_.confidence
    assert "braking" in inside.evidence["method"]


# ---------------------------------------------------------------- semi with trailer: one rectangle, penalised in turns
def _veering_heavy(b_type: str, veer: float) -> dict:
    """Two-way road with a centre line; B (b_type, 21 m x 2.59 m either way) veers left across the line from 3 s at
    `veer` m/s lateral (16 deg of heading at 3.5 m/s)."""
    sc = _two_way_scene(lambda t: -1.83 + max(0.0, t - 3.0) * veer)
    sc["vehicles"][1].update(type=b_type, size=[21.0, 2.59])
    return sc


def test_a_semi_trailers_footprint_facts_lose_confidence_when_it_turns_and_say_why():
    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-21T00:00:00Z", location_type="multilane_road"
    )

    def loc(sc):
        return next(
            f
            for f in facts_stage.extract(sc, meta, {"confidence": 0.85})
            if f.type == "left_of_center" and f.actor == "B"
        )

    rigid, trailer = loc(_veering_heavy("box_truck", 3.5)), loc(_veering_heavy("semi_trailer", 3.5))
    assert trailer.confidence == pytest.approx(rigid.confidence * facts_stage.TRAILER_TURN_FACTOR, abs=0.002)
    assert "trailer" in trailer.evidence["method"] and "trailer" not in rigid.evidence["method"]
    # driving straight, the trailer follows the tractor: no penalty
    straight_rigid, straight = loc(_veering_heavy("box_truck", 0.0)), loc(_veering_heavy("semi_trailer", 0.0))
    assert straight.confidence == straight_rigid.confidence


def test_the_report_warns_when_a_semi_trailer_turned():
    meta = CaseMeta(
        case_id="x", evidence_sha256="0" * 64, received_at="2026-11-21T00:00:00Z", location_type="multilane_road"
    )
    sc = _veering_heavy("semi_trailer", 3.5)
    facts = facts_stage.extract(sc, meta, {"confidence": 0.85})
    w = facts_stage.articulated_warning(sc, facts)
    assert w is not None and "B" in w and "trailer" in w and "one rectangle" in w
    assert facts_stage.articulated_warning(_veering_heavy("box_truck", 3.5), facts) is None


# ---------------------------------------------------------------- changing a case's vehicle types: no re-detection
def test_changing_vehicle_types_reruns_only_reconstruction_and_keeps_the_verdict_before(clip):
    from crashlens import store

    case = _ready_case(clip)
    assert (
        client.post(f"/cases/{case}/calibration", json={**GOOD, "other": {"frame": 5, "u": 120, "v": 130}}).status_code
        == 200
    )
    d = store.DATA_DIR / "cases" / case
    det_before = (d / "detections.json").stat().st_mtime_ns
    r = client.post(f"/cases/{case}/vehicle-types", json={"vehicle_type": "semi_trailer", "other_type": "bus"})
    assert r.status_code == 200, r.text
    assert (d / "detections.json").stat().st_mtime_ns == det_before  # detections reused, not re-run
    assert client.get(f"/cases/{case}").json()["vehicle_type"] == "semi_trailer"
    cal = client.get(f"/cases/{case}/calibration").json()
    assert cal["other_type"] == "bus" and cal["other_type_source"] == "user"
    tc = client.get(f"/cases/{case}/type-change").json()
    assert tc["changed"] == {"A": ["compact_sedan", "semi_trailer"], "B": [tc["changed"]["B"][0], "bus"]}
    assert "before" in tc and "after" in tc and tc["stage"] in ("done", "failed")


def test_changing_vehicle_types_rejects_unknown_types_and_busy_cases(clip):
    case = _ready_case(clip)  # awaiting calibration: nothing to re-run yet
    assert client.post(f"/cases/{case}/vehicle-types", json={"vehicle_type": "semi_trailer"}).status_code == 409
    assert (
        client.post(f"/cases/{case}/calibration", json={**GOOD, "other": {"frame": 5, "u": 120, "v": 130}}).status_code
        == 200
    )
    assert client.post(f"/cases/{case}/vehicle-types", json={"vehicle_type": "tank"}).status_code == 422
    assert client.get(f"/cases/{case}/type-change").json() == {"changed": False}  # no change made (not an error)


@pytest.mark.parametrize("name", ["left-turn", "rear-end", "red-light"])
def test_with_the_measured_realistic_error_the_ground_truth_samples_are_never_charged_to_the_wrong_driver(name):
    """With the measured KITTI-TEST error model (realistic calibration), the margins may make CrashLens abstain on the
    ground-truth scenes, but whatever fires never charges the wrong driver."""
    truth = json.loads((SAMPLES / name / "truth.json").read_text())
    meta = CaseMeta(
        case_id=name,
        evidence_sha256="0" * 64,
        received_at="2026-01-01T00:00:00Z",
        location_type=truth["meta"]["location_type"],
        posted_limit_mph=truth["meta"]["posted_limit_mph"],
    )
    scene = {k: v for k, v in truth.items() if k != "meta"}
    facts = facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})
    res = evaluate(facts, load_rules(), "A")
    wrong = "A" if truth["meta"]["expect"].strip()[0] == "B" else "B"
    assert res.split is None or res.split.model_dump()[wrong] < 0.5


def _truth_facts(path: Path, lead_shift_m: float = 0.0):
    truth = json.loads(path.read_text())
    meta = CaseMeta(
        case_id="t",
        evidence_sha256="0" * 64,
        received_at="2026-01-01T00:00:00Z",
        location_type=truth["meta"]["location_type"],
        posted_limit_mph=truth["meta"]["posted_limit_mph"],
    )
    scene = {k: v for k, v in truth.items() if k != "meta"}
    return facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})


def test_a_following_gap_needs_both_cars_confidently_in_the_same_lane(well_calibrated):
    """Owner: the following-gap rule only applies when both vehicles are confidently in the same lane. In the cut-in,
    the car ahead is still in the next lane 3 s before the impact: no following gap; A is not charged."""
    facts = _truth_facts(SAMPLES / "expanded" / "cut-in" / "truth.json")
    assert not [f for f in facts if f.type == "following_time_gap"]
    res = evaluate(facts, load_rules(), "A")
    assert res.split is not None and res.split.B > 0.5, res.fired_rules
    same_lane = _truth_facts(SAMPLES / "rear-end" / "truth.json")
    assert [f for f in same_lane if f.type == "following_time_gap"]


def test_a_car_the_forward_camera_sees_ahead_is_ahead_whatever_the_calibration_error():
    """Owner: A is the camera car; a B the forward camera sees has positive depth, so A follows it. That needs no
    world-coordinate margin: even with the measured realistic error model the follower is A."""
    imp = next(f for f in _truth_facts(SAMPLES / "rear-end" / "truth.json") if f.type == "impact")
    assert imp.value["impact_type"] == "rear_end" and imp.value["follower_certain"] is True


def test_a_car_beside_the_camera_car_leaves_the_order_ambiguous():
    """B more than half a lane to the side (or overlapping A along the road) is beside A, not ahead of it."""
    truth = json.loads((SAMPLES / "rear-end" / "truth.json").read_text())
    for p in truth["vehicles"][1]["track"]:
        p["x"] -= 3.66  # B one lane over
    m = truth["meta"]
    meta = CaseMeta(case_id="t", evidence_sha256="0" * 64, received_at="2026-01-01T00:00:00Z",
                    location_type=m["location_type"], posted_limit_mph=m["posted_limit_mph"])  # fmt: skip
    scene = {k: v for k, v in truth.items() if k != "meta"}
    facts = facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})
    imp = next(f for f in facts if f.type == "impact")
    assert imp.value.get("follower_certain") is False


def test_with_a_well_calibrated_camera_the_follower_is_clear(well_calibrated):
    imp = next(f for f in _truth_facts(SAMPLES / "rear-end" / "truth.json") if f.type == "impact")
    assert imp.value["follower_certain"] is True


def _with_lane(path: Path, left_x: float, shift_b_world=None) -> tuple[dict, CaseMeta]:
    """A truth scene with each sample's lane-relative position as the paint would give it (A's lane's left line at
    x = left_x at the start, lanes rightward), optionally with B's world x distorted afterwards."""
    truth = json.loads(path.read_text())
    lw = truth["road"]["lane_width_m"]
    for v in truth["vehicles"]:
        for p in v["track"]:
            p["lane"] = (p["x"] - left_x) / lw
    if shift_b_world:
        for p in truth["vehicles"][1]["track"]:
            p["x"] += shift_b_world(p)
    m = truth["meta"]
    meta = CaseMeta(case_id="t", evidence_sha256="0" * 64, received_at="2026-01-01T00:00:00Z",
                    location_type=m["location_type"], posted_limit_mph=m["posted_limit_mph"])  # fmt: skip
    return {k: v for k, v in truth.items() if k != "meta"}, meta


def _facts(scene, meta):
    return facts_stage.extract(scene, meta, {"confidence": 0.85, "signals_inferred": ["SB"]})


def test_a_lane_change_is_read_from_the_paint_when_it_is_visible(well_calibrated):
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    lc = [f for f in _facts(scene, meta) if f.type == "lane_change"]
    assert [f.actor for f in lc] == ["B"] and lc[0].value["basis"] == "lane paint"


def test_a_drift_within_the_lane_is_not_a_lane_change(well_calibrated):
    scene, meta = _with_lane(SAMPLES / "expanded" / "rear-end-drift" / "truth.json", left_x=3.66)
    assert not [f for f in _facts(scene, meta) if f.type == "lane_change"]


def test_world_drift_that_tracks_the_range_is_ignored_when_the_paint_says_no_lane_change():
    """The bias-drift signature: B's world position slides sideways as it gets closer (calibration bias changing with
    range), its heading doesn't change, and the paint says it stayed in its lane. With the real measured model."""
    scene, meta = _with_lane(SAMPLES / "rear-end" / "truth.json", left_x=3.66,
                             shift_b_world=lambda p: -0.6 * max(0.0, p["t"] - 2.0))  # fmt: skip
    assert not [f for f in _facts(scene, meta) if f.type == "lane_change"]


def test_without_paint_the_world_lane_change_has_lower_confidence_and_says_so(well_calibrated):
    truth = json.loads((SAMPLES / "expanded" / "cut-in" / "truth.json").read_text())
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    for v in scene["vehicles"]:
        for p in v["track"]:
            p.pop("lane")
    lc = [f for f in _facts(scene, meta) if f.type == "lane_change"]
    assert lc and lc[0].value["basis"] == "world coordinates (no lane paint)"
    del truth


def test_same_lane_for_the_following_gap_comes_from_the_paint(well_calibrated):
    scene, meta = _with_lane(SAMPLES / "rear-end" / "truth.json", left_x=3.66)
    gap = [f for f in _facts(scene, meta) if f.type == "following_time_gap"]
    assert gap and gap[0].value["same_lane_basis"] == "lane paint"


def test_the_centre_line_distance_comes_from_the_paint(well_calibrated):
    scene, meta = _with_lane(SAMPLES / "expanded" / "head-on" / "truth.json", left_x=0.0)
    scene["road"]["centre_line_x"] = 0.0
    loc = [f for f in _facts(scene, meta) if f.type == "left_of_center" and f.actor == "B"]
    assert loc and loc[0].value["basis"] == "lane paint"
    assert loc[0].value["over_at_impact_m"] == pytest.approx(1.52, abs=0.1)


def test_a_cut_in_is_causal_when_the_lead_entered_inside_the_followers_avoidance_time(well_calibrated):
    """Owner's causation fix: the lane change may charge B only if B entered A's lane (fully) less than A's
    required avoidance time (reaction + stopping at A's speed) before the impact."""
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    lc = next(f for f in _facts(scene, meta) if f.type == "lane_change" and f.actor == "B")
    assert lc.value["entry_margin_s"] > 2 * lc.value["entry_margin_s_sigma"]
    res = evaluate(_facts(scene, meta), load_rules(), "A")
    assert ("unsafe_lane_change", "B") in {(r.rule_id, r.charges) for r in res.fired_rules}


def test_an_overshoot_past_the_lane_near_the_camera_does_not_count_as_entering_it(well_calibrated):
    """Close to the camera the reconstruction can overshoot B's sideways position past A's lane (seen on the rendered
    lane-change sample). Counting that as an entry was tried (2026-12-17) and reverted: under the noise harness the
    same pattern (outside, inside, then past the far edge) is what range-dependent calibration bias does to the car
    ahead in a rear-end, and it charged B (rear-end-drift 0 -> 9 wrong-driver trials of 200, clicked/smooth). So the
    changer must still be inside the lane on its last measured sample, and this cut-in abstains instead."""
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    for p in scene["vehicles"][1]["track"]:
        if p["t"] >= 4.3:
            p["x"] += 1.8 * min(1.0, (p["t"] - 4.3) / 0.4)
            p.pop("lane", None)
    lc = next(f for f in _facts(scene, meta) if f.type == "lane_change" and f.actor == "B")
    assert not lc.value.get("entry_margin_s", -1) > 0, lc.value


def test_a_rule_lists_each_fact_once_even_when_two_conditions_test_the_same_fact(well_calibrated):
    """unsafe_lane_change tests lane_change twice (the move, and the entry margin): the fired rule names the fact once
    (the results page keys its list by fact id)."""
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    res = evaluate(_facts(scene, meta), load_rules(), "A")
    lc = next(r for r in res.fired_rules if r.rule_id == "unsafe_lane_change")
    assert len(lc.fact_ids) == len(set(lc.fact_ids)) >= 1


def test_a_jump_from_one_side_straight_past_the_other_is_not_an_entry(well_calibrated):
    """Noise can make the car ahead look like it went from outside A's lane on one side to beyond it on the other
    without ever being measured inside: that is not an entry (it charged the lead car in rear-ends under the noise
    harness). An entry needs a measured sample fully inside the lane."""
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    track = scene["vehicles"][1]["track"]
    x_start = track[0]["x"]
    for p in track:  # in its own lane (left of A) until 4.0 s, then 1.8 m right of A's lane centre: never inside
        p["x"] = x_start if p["t"] < 4.0 else 5.49 + 1.8
        p.pop("lane", None)
    for f in _facts(scene, meta):
        if f.type == "lane_change" and f.actor == "B":
            assert not f.value.get("entry_margin_s", -1) > 0, f.value


def test_a_car_that_dips_into_the_lane_and_goes_back_did_not_enter_it(well_calibrated):
    """B moves into A's lane and back to its own side before the impact: no entry, so no lane-change charge."""
    scene, meta = _with_lane(SAMPLES / "expanded" / "cut-in" / "truth.json", left_x=3.66)
    track = scene["vehicles"][1]["track"]
    x_start = track[0]["x"]
    for p in track:
        if p["t"] >= 4.5:
            p["x"] = x_start  # back in its own lane for the last half second
            p.pop("lane", None)
    for f in _facts(scene, meta):
        if f.type == "lane_change" and f.actor == "B":
            assert not f.value.get("entry_margin_s", -1) > 0, f.value


def test_a_lead_car_established_in_the_lane_is_not_charged_for_a_lane_change(well_calibrated, monkeypatch):
    """A spurious sideways move (world coordinates, no paint: the fallback path) of a car that was in A's lane from
    the start of the clip: it never entered A's lane within A's avoidance time, so no lane-change charge."""
    from crashlens.fault import error_model as em

    monkeypatch.setattr(em, "LANE", None)
    scene, meta = _with_lane(SAMPLES / "rear-end" / "truth.json", left_x=3.66)
    for p in scene["vehicles"][1]["track"]:  # B appears to slide most of a lane left before the impact (noise)
        bump = 3.0 if p["t"] >= 3.2 else 0.0
        p["x"] -= bump
        p.pop("lane")
    facts = _facts(scene, meta)
    assert [f for f in facts if f.type == "lane_change" and f.actor == "B"], "the world fallback sees a lane change"
    for f in facts:
        if f.type == "lane_change" and f.actor == "B":
            assert not f.value.get("entry_margin_s", -1) > 0
    res = evaluate(facts, load_rules(), "A")
    assert "unsafe_lane_change" not in {r.rule_id for r in res.fired_rules}


def test_calibration_check_sees_yellow_paint(clip):
    """The live check reads the frame in colour: a yellow line with little luminance contrast still snaps."""
    import cv2 as _cv2

    from crashlens import store
    from crashlens.schemas import FramesManifest

    case = _ready_case(clip)
    d = store.case_dir(case)
    fr = FramesManifest.model_validate_json((d / "frames.json").read_text())
    path = d / fr.dir / fr.frames[0].file
    h, w = _cv2.imread(str(path)).shape[:2]
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = (118, 120, 122)
    img[:, w // 2 - 2 : w // 2 + 2] = (20, 135, 150)  # yellow: ~6 grey levels above the road
    _cv2.imwrite(str(path), img)
    pts = [[w // 2 + 2, int(0.8 * h)], [w - 60, int(0.8 * h)], [w - 90, int(0.5 * h)], [w // 2 + 30, int(0.5 * h)]]
    r = client.post(f"/cases/{case}/calibration/check", json={**GOOD, "points": pts})
    assert r.json()["corners"][0]["snapped"], r.json()["corners"][0]


def test_a_case_without_a_reconstruction_report_answers_null_not_404():
    from crashlens import store

    assert client.get("/cases/demo-left-turn/recon").json() is None  # results-only sample: no report
    assert client.get("/cases/no-such-case/recon").status_code == 404  # an unknown case is still a 404
    assert store.FIXTURES_DIR.is_dir()
