"""The sample viewer's data (scripts/sample_viewer.py): ghost paths from truth.json drawn around the reconstruction,
and the measured error shown beside them, computed the same way as the eval (B's position relative to A, so no
alignment can flatter it). Plus the guard that keeps the local-only real clips out of git and out of any build."""

import math
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import sample_viewer as sv  # noqa: E402


def _track(fn, t0=0.0, t1=5.0, dt=0.1, kind="measured"):
    out, t = [], t0
    while t <= t1 + 1e-9:
        x, y, h, v = fn(t)
        out.append({"t": round(t, 3), "x": x, "y": y, "heading": h, "speed": v, "kind": kind})
        t += dt
    return out


def _scene(a, b, impact_t=5.0):
    return {"clip_offset_s": 0.0, "impact": {"t": impact_t, "pos": [0, 0]},
            "vehicles": [{"id": "A", "track": a}, {"id": "B", "track": b}]}


def _truth(a, b, impact_t=5.0):
    return {"vehicles": [{"track": a}, {"track": b}], "impact": {"t": impact_t}}


NORTH = math.pi / 2


def test_a_perfect_reconstruction_in_another_frame_has_zero_error_and_ghosts_on_the_paths():
    # truth: A north at 10 m/s from y=-50; B 20 m ahead in the same lane. Reconstruction: same motion, shifted and
    # rotated 90 degrees (its own frame). The relative error is 0 and the ghosts land on the reconstructed paths.
    ta = _track(lambda t: (0.0, -50 + 10 * t, NORTH, 10.0))
    tb = _track(lambda t: (0.0, -30 + 5 * t, NORTH, 5.0))
    ra = _track(lambda t: (100 - 50 + 10 * t, 7.0, 0.0, 10.0))  # heading east in the reconstruction's frame
    rb = _track(lambda t: (100 - 30 + 5 * t, 7.0, 0.0, 5.0))
    out = sv.truth_overlay(_scene(ra, rb), _truth(ta, tb))
    assert out["error"]["b_rel_m"] == pytest.approx(0.0, abs=1e-6)
    for p, q in zip(out["paths"]["B"], rb):
        assert (p[1], p[2]) == pytest.approx((q["x"], q["y"]), abs=1e-6)


def test_the_error_is_b_relative_to_a_at_the_last_moment_the_eval_scores():
    ta = _track(lambda t: (0.0, 10 * t, NORTH, 10.0))
    tb = _track(lambda t: (0.0, 30 + 5 * t, NORTH, 5.0))
    ra = _track(lambda t: (0.0, 10 * t, NORTH, 10.0))
    rb = _track(lambda t: (1.5, 30 + 5 * t, NORTH, 5.0))  # 1.5 m to the side of where B truly was
    out = sv.truth_overlay(_scene(ra, rb), _truth(ta, tb))
    assert out["error"]["b_rel_m"] == pytest.approx(1.5, abs=1e-6)
    assert out["error"]["t"] <= 5.0 - 0.3 + 1e-9  # the eval stops 0.3 s before the impact (contact frames)


def test_only_measured_reconstruction_samples_are_scored():
    ta = _track(lambda t: (0.0, 10 * t, NORTH, 10.0))
    tb = _track(lambda t: (0.0, 30 + 5 * t, NORTH, 5.0))
    ra = _track(lambda t: (0.0, 10 * t, NORTH, 10.0))
    rb = _track(lambda t: (9.0, 30 + 5 * t, NORTH, 5.0), kind="assumed")
    assert sv.truth_overlay(_scene(ra, rb), _truth(ta, tb))["error"] is None


def test_the_caption_says_what_the_verdict_is_or_that_it_abstained():
    ok = {"status": "ok", "split": {"A": 0.0, "B": 1.0}, "split_range": None, "confidence_level": "normal",
          "fired_rules": [{"title": "Ran a red light", "charges": "B", "statute": "Tex. Transp. Code § 544.007(d)"}]}
    assert sv.caption(ok) == "B 100 % · Ran a red light (§ 544.007(d))"
    assert sv.caption({"status": "insufficient_evidence", "split": None, "fired_rules": []}) == "Insufficient evidence"
    wide = {**ok, "split_range": {"B": [0.5, 1.0]}, "confidence_level": "low"}
    assert sv.caption(wide).startswith("B · 50–100 %")  # a wide range never shows a single big number


def test_local_only_clips_are_not_in_git_or_any_build():
    """carcrash1.mp4 and dashcam-rear-end.mp4 (and anything in backend/data/local-samples/) are third-party footage:
    never committed, never bundled."""
    problems = sv.find_local_clip_leaks(ROOT)
    assert problems == [], problems


def test_the_leak_check_catches_a_clip_copied_into_a_build(tmp_path):
    (tmp_path / "backend" / "data" / "local-samples").mkdir(parents=True)
    clip = tmp_path / "backend" / "data" / "local-samples" / "carcrash1.mp4"
    clip.write_bytes(b"not really a video, but the same bytes")
    dist = tmp_path / "frontend" / "dist" / "assets"
    dist.mkdir(parents=True)
    (dist / "renamed.mp4").write_bytes(clip.read_bytes())  # renamed: caught by its content hash
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    problems = sv.find_local_clip_leaks(tmp_path)
    assert any("renamed.mp4" in p for p in problems)


def test_frames_derived_from_a_local_clip_are_caught_too(tmp_path):
    """A Pexels clip may be used for derived data (scene, measurements: JSON) in the public build, never as video or
    frames. Anything else whose path names a configured local sample is a leak, in git or in a build."""
    import json

    local = tmp_path / "backend" / "data" / "local-samples"
    local.mkdir(parents=True)
    (local / "samples.json").write_text(json.dumps({"samples": [{"slug": "pexels-31901299", "file": "drive.mp4"}]}))
    pub = tmp_path / "frontend" / "public" / "samples" / "pexels-31901299"
    pub.mkdir(parents=True)
    (pub / "scene.json").write_text("{}")  # derived data: allowed
    (pub / "poster.jpg").write_bytes(b"jpeg")  # a frame from the clip: not allowed
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    problems = sv.find_local_clip_leaks(tmp_path)
    assert any("poster.jpg" in p for p in problems)
    assert not any("scene.json" in p for p in problems)


def test_adding_a_sample_to_the_index_keeps_the_others_and_refuses_a_duplicate(tmp_path):
    import json

    index = tmp_path / "index.json"
    index.write_text(json.dumps({"samples": [{"slug": "red-light"}, {"slug": "left-turn"}]}))
    sv.add_to_index(index, {"slug": "lane-change", "title": "Unsafe lane change"})
    assert [s["slug"] for s in json.loads(index.read_text())["samples"]] == ["red-light", "left-turn", "lane-change"]
    with pytest.raises(SystemExit):
        sv.add_to_index(index, {"slug": "lane-change"})


def test_notes_come_from_each_samples_committed_verdict(tmp_path, monkeypatch):
    import json

    pub = tmp_path / "samples"
    for slug, v in (("a", {"status": "ok", "split": {"A": 0, "B": 1}, "facts": []}),
                    ("b", {"status": "insufficient_evidence", "split": None, "facts": []})):
        (pub / slug).mkdir(parents=True)
        (pub / slug / "verdict.json").write_text(json.dumps(v))
    (pub / "index.json").write_text(json.dumps({"samples": [{"slug": "a"}, {"slug": "b"}]}))
    monkeypatch.setattr(sv, "PUBLIC", pub)
    sv.refresh_notes()
    items = json.loads((pub / "index.json").read_text())["samples"]
    assert "abstain_note" not in items[0]
    assert items[1]["abstain_note"] == "Abstains: no rule had enough measured evidence to apply."


def test_replacing_a_sample_moves_the_old_files_aside_and_drops_its_index_entry(tmp_path, monkeypatch):
    import json

    pub, fix, bak = tmp_path / "samples", tmp_path / "fixtures", tmp_path / "backup"
    (pub / "x").mkdir(parents=True)
    (pub / "x" / "scene.json").write_text("{}")
    (fix / "sample-x").mkdir(parents=True)
    (pub / "index.json").write_text(json.dumps({"samples": [{"slug": "x"}, {"slug": "y"}]}))
    monkeypatch.setattr(sv, "PUBLIC", pub)
    monkeypatch.setattr(sv, "FIXTURES", fix)
    sv.set_aside("x", bak)
    assert not (pub / "x").exists() and not (fix / "sample-x").exists()
    assert (bak / "x" / "scene.json").exists() and (bak / "sample-x").exists()
    assert [s["slug"] for s in json.loads((pub / "index.json").read_text())["samples"]] == ["y"]
