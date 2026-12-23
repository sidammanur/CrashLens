"""The Pages deploy checks its build before publishing (scripts/check_clips.py, standard library only): a video file
in the build must be a synthetic sample's footage (listed as synthetic in public/samples/index.json) or a real clip
Sid has cleared by name (scripts/cleared_clips.json). Anything else fails the deploy."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import check_clips as cc  # noqa: E402


def _site(tmp_path, cleared=()):
    dist = tmp_path / "dist"
    (dist / "samples" / "red-light").mkdir(parents=True)
    (dist / "samples" / "red-light" / "footage.mp4").write_bytes(b"render")
    (dist / "samples" / "index.json").write_text(json.dumps({"samples": [{"slug": "red-light", "kind": "synthetic"}]}))
    allow = tmp_path / "cleared.json"
    allow.write_text(json.dumps({"cleared": list(cleared)}))
    return dist, allow


def test_a_build_with_only_synthetic_footage_passes(tmp_path):
    dist, allow = _site(tmp_path)
    assert cc.build_problems(dist, allow) == []


def test_an_uncleared_real_clip_fails_even_renamed(tmp_path):
    dist, allow = _site(tmp_path)
    (dist / "assets").mkdir()
    (dist / "assets" / "clip.mp4").write_bytes(b"real footage")
    assert any("clip.mp4" in p for p in cc.build_problems(dist, allow))


def test_a_cleared_clip_passes_by_name(tmp_path):
    dist, allow = _site(tmp_path, cleared=["dashcam-rear-end.mp4"])
    (dist / "samples" / "rear").mkdir()
    (dist / "samples" / "rear" / "dashcam-rear-end.mp4").write_bytes(b"cleared")
    assert cc.build_problems(dist, allow) == []


def test_the_committed_allowlist_clears_nothing_yet():
    assert json.loads((ROOT / "backend" / "scripts" / "cleared_clips.json").read_text())["cleared"] == []
