import hashlib
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest
from fastapi.testclient import TestClient

from crashlens import store, uploads
from crashlens.api import app
from crashlens.pipeline import impact as imp
from crashlens.pipeline import video as vid
from synth import make_video

client = TestClient(app)
FORM = {"location_type": "intersection_signal", "user_vehicle": "A", "description": "test"}


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "crash.mp4")


def upload(path, name=None, form=None, data=None):
    body = data if data is not None else path.read_bytes()
    return client.post("/cases", data=form or FORM, files={"video": (name or path.name, body, "video/mp4")})


@pytest.fixture
def case(clip):
    r = upload(clip)
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------------- pure functions
def test_robust_z_peaks_at_outlier_and_survives_flat_series():
    x = np.full(100, 2.0)
    x[40] = 30.0
    assert int(np.argmax(imp.robust_z(x))) == 40
    assert np.all(np.isfinite(imp.robust_z(np.zeros(50))))


def test_peak_time_none_below_threshold_and_onset_of_burst():
    t = np.arange(100) / 30
    assert imp.peak_time(np.random.default_rng(1).normal(2, 0.05, 100), t, 8.0)[0] is None
    x = np.full(100, 2.0)
    x[50:53] = [40, 60, 30]
    assert imp.peak_time(x, t, 8.0)[0] == pytest.approx(50 / 30)


def test_combine_rules():
    assert imp.combine(5.0, 5.3) == 5.0  # agree -> earliest
    assert imp.combine(5.0, 2.0) == 5.0  # disagree -> visual
    assert imp.combine(None, 2.0) == 2.0
    assert imp.combine(None, None) is None


def test_window_times_clamps_and_counts():
    assert len(vid.window_times(5.0, 8.0)[2]) == 70
    s, _, ts = vid.window_times(1.0, 8.0)  # clamped at clip start: [0, 3] -> 30
    assert s == 0.0 and len(ts) == 30
    _, _, ts = vid.window_times(7.5, 8.0)  # clamped at the end: [2.5, 8] -> 55
    assert len(ts) == 55 and ts[0] == 2.5


def test_audio_skipped_without_ffmpeg(monkeypatch, clip):
    monkeypatch.setattr(imp.shutil, "which", lambda _: None)
    assert imp.audio_onset(clip) is None


# ---------------------------------------------------------------- upload
def test_upload_hashes_raw_bytes_and_runs_ingest(clip, case):
    assert case["evidence_sha256"] == hashlib.sha256(clip.read_bytes()).hexdigest()
    assert case["received_at"].endswith("Z")
    cid = case["case_id"]
    meta = client.get(f"/cases/{cid}").json()
    assert meta["sample"] is False and meta["evidence_sha256"] == case["evidence_sha256"]
    stored = store.case_dir(cid) / "original.mp4"
    assert hashlib.sha256(stored.read_bytes()).hexdigest() == case["evidence_sha256"]
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "awaiting_impact"


def test_visual_impact_estimate_within_200ms(case):
    info = client.get(f"/cases/{case['case_id']}/video-info").json()
    assert info["impact"]["auto_t"] == pytest.approx(5.0, abs=0.2)
    assert info["impact"]["signals"]["visual"]["t"] == info["impact"]["auto_t"]
    assert info["impact"]["signals"]["audio"] is None  # no ffmpeg here -> skipped, not failed
    assert info["impact"]["confirmed_t"] is None
    assert info["evidence_sha256"] == case["evidence_sha256"]
    assert (
        info["fps"] == pytest.approx(30) and info["width"] == 320 and info["duration_s"] == pytest.approx(8, abs=0.05)
    )
    assert len(info["thumbs"]) == 16  # 2 fps over 8 s


def test_no_impact_clip_gives_null_auto_t(tmp_path):
    flat = make_video(tmp_path / "calm.mp4", seconds=4, shake_at=None)
    cid = upload(flat).json()["case_id"]
    assert client.get(f"/cases/{cid}/video-info").json()["impact"]["auto_t"] is None


def test_confirm_impact_extracts_70_frames_at_10fps(case):
    cid = case["case_id"]
    r = client.post(f"/cases/{cid}/impact", json={"t": 5.0})
    assert r.status_code == 200
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "awaiting_calibration"
    m = client.get(f"/cases/{cid}/frames-info").json()
    assert m["fps"] == 10 and m["clip_start_s"] == 0.0 and m["impact_t_clip"] == 5.0
    assert m["evidence_sha256"] == case["evidence_sha256"]
    assert len(m["frames"]) == 70
    assert [f["t"] for f in m["frames"][:3]] == [0.0, 0.1, 0.2]
    assert m["frames"][50]["src_t"] == pytest.approx(5.0)
    assert client.get(f"/cases/{cid}/video-info").json()["impact"]["confirmed_t"] == 5.0
    r = client.get(f"/cases/{cid}/frames/69")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.content[:2] == b"\xff\xd8"
    assert client.get(f"/cases/{cid}/frames/70").status_code == 404


def test_reconfirm_replaces_frames_and_clamps(case):
    cid = case["case_id"]
    client.post(f"/cases/{cid}/impact", json={"t": 5.0})
    client.post(f"/cases/{cid}/impact", json={"t": 1.0})
    m = client.get(f"/cases/{cid}/frames-info").json()
    assert len(m["frames"]) == 30 and m["clip_start_s"] == 0.0 and m["impact_t_clip"] == 1.0
    assert len(list((store.case_dir(cid) / m["dir"]).glob("*.jpg"))) == 30
    assert len(list(store.case_dir(cid).glob("frames-*"))) == 1  # the old run's dir is gone
    assert client.get(f"/cases/{cid}/frames/30").status_code == 404


@pytest.mark.parametrize("t", [-0.1, 8.5, 1e9])
def test_bad_impact_t_rejected(case, t):
    assert client.post(f"/cases/{case['case_id']}/impact", json={"t": t}).status_code == 422


def test_impact_before_analysis_is_409_and_unknown_case_404(case):
    assert client.post("/cases/doesnotexist/impact", json={"t": 1}).status_code == 404
    d = store.case_dir(case["case_id"])
    (d / "status.json").write_text(json.dumps({"stage": "analyzing", "percent": 5, "message": "", "updated_at": "x"}))
    assert client.post(f"/cases/{case['case_id']}/impact", json={"t": 1}).status_code == 409


def test_thumb_and_frame_bounds_and_junk_index(case):
    cid = case["case_id"]
    assert client.get(f"/cases/{cid}/thumbs/0").status_code == 200
    assert client.get(f"/cases/{cid}/thumbs/16").status_code == 404
    assert client.get(f"/cases/{cid}/thumbs/-1").status_code == 404
    assert client.get(f"/cases/{cid}/thumbs/abc").status_code == 422
    assert client.get(f"/cases/{cid}/frames/0").status_code == 404  # not extracted yet


def test_video_supports_range(case):
    r = client.get(f"/cases/{case['case_id']}/video", headers={"Range": "bytes=0-99"})
    assert r.status_code == 206 and len(r.content) == 100
    assert r.headers["content-type"] == "video/mp4" and r.headers["content-range"].startswith("bytes 0-99/")


# ---------------------------------------------------------------- rejects
def _no_leftovers():
    cases = store.DATA_DIR / "cases"
    assert not cases.exists() or not any(cases.iterdir())


def test_rejects_wrong_extension(clip):
    r = upload(clip, name="crash.avi")
    assert r.status_code == 415 and ".mp4" in r.json()["detail"]
    _no_leftovers()


def test_rejects_non_video_bytes(tmp_path):
    r = upload(tmp_path, name="fake.mp4", data=b"this is not a video" * 1000)
    assert r.status_code == 400 and "couldn't be opened as a video" in r.json()["detail"]
    _no_leftovers()


def test_rejects_empty_file(tmp_path):
    assert upload(tmp_path, name="e.mp4", data=b"").status_code == 400
    _no_leftovers()


def test_rejects_too_large_while_streaming(clip, monkeypatch):
    monkeypatch.setattr(uploads, "MAX_BYTES", 1000)
    monkeypatch.setattr(uploads, "CHUNK", 256)
    r = upload(clip)
    assert r.status_code == 413 and "limit" in r.json()["detail"]
    _no_leftovers()


def test_rejects_declared_oversize_before_parsing(clip, monkeypatch):
    monkeypatch.setattr(uploads, "MAX_BYTES", 10)
    r = client.post("/cases", data=FORM, files={"video": ("a.mp4", b"x" * (2 * 1024 * 1024), "video/mp4")})
    assert r.status_code == 413
    _no_leftovers()


def test_rejects_too_long(clip, monkeypatch):
    monkeypatch.setattr(uploads, "MAX_DURATION_S", 3.0)
    r = upload(clip)
    assert r.status_code == 422 and "limit" in r.json()["detail"]
    _no_leftovers()


@pytest.mark.parametrize(
    "bad",
    [
        {"location_type": "moon"},
        {"user_vehicle": "C"},
        {"posted_limit_mph": "200"},
        {"surface": "icy"},
        {"description": "x" * 2001},
    ],
)
def test_rejects_bad_form_fields(clip, bad):
    assert upload(clip, form={**FORM, **bad}).status_code == 422
    _no_leftovers()


def test_optional_fields_stored(clip):
    r = upload(clip, form={**FORM, "posted_limit_mph": "35", "weather": "rain", "surface": "wet"})
    meta = client.get(f"/cases/{r.json()['case_id']}").json()
    assert (meta["posted_limit_mph"], meta["weather"], meta["surface"]) == (35, "rain", "wet")


# ---------------------------------------------------------------- visibility
def test_fixtures_hidden_without_flag(case, monkeypatch):
    assert "demo-left-turn" in [c["case_id"] for c in client.get("/cases").json()]
    monkeypatch.delenv("CRASHLENS_INCLUDE_FIXTURES")
    listed = [c["case_id"] for c in client.get("/cases").json()]
    assert listed == [case["case_id"]]
    assert client.get("/cases/demo-left-turn").status_code == 404


def test_list_is_newest_first(clip):
    a = upload(clip).json()["case_id"]
    store_dir = store.case_dir(a) / "case.json"
    meta = json.loads(store_dir.read_text())
    store_dir.write_text(json.dumps({**meta, "received_at": "2020-01-01T00:00:00Z"}))
    b = upload(clip).json()["case_id"]
    ids = [c["case_id"] for c in client.get("/cases").json() if not c["sample"]]
    assert ids == [b, a]


# ---------------------------------------------------------------- iteration 2
def test_onset_is_first_frame_of_spike_with_shake_at_3_2s(tmp_path):
    c = make_video(tmp_path / "s.mp4", seconds=8, shake_at=3.2)
    cid = upload(c).json()["case_id"]
    assert client.get(f"/cases/{cid}/video-info").json()["impact"]["auto_t"] == pytest.approx(3.2, abs=0.1)


def test_onset_walks_back_to_first_sample_above_threshold():
    t = np.arange(100) / 30
    x = np.full(100, 2.0)
    x[50:53] = [25, 30, 80]  # the loudest frame is the last one
    assert imp.peak_time(x, t, 8.0)[0] == pytest.approx(50 / 30)


def test_concurrent_confirms_exactly_one_wins(case):
    cid = case["case_id"]
    with ThreadPoolExecutor(6) as ex:
        codes = list(ex.map(lambda _: client.post(f"/cases/{cid}/impact", json={"t": 5.0}).status_code, range(6)))
    assert codes.count(200) == 1 and codes.count(409) == 5
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "awaiting_calibration"
    m = client.get(f"/cases/{cid}/frames-info").json()
    assert len(m["frames"]) == 70
    d = store.case_dir(cid)
    assert all((d / m["dir"] / f["file"]).is_file() for f in m["frames"])
    assert client.get(f"/cases/{cid}/frames/69").status_code == 200


def test_second_confirm_while_extracting_is_409(case):
    cid = case["case_id"]
    d = store.case_dir(cid)
    (d / "status.json").write_text(
        json.dumps({"stage": "extracting", "percent": 5, "message": "", "updated_at": _ago(5)})
    )
    assert client.post(f"/cases/{cid}/impact", json={"t": 5.0}).status_code == 409


def _ago(seconds: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_stale_running_status_reported_failed_and_reingest_recovers(case):
    cid = case["case_id"]
    d = store.case_dir(cid)
    for f in ("impact.json", "video.json"):
        (d / f).unlink()
    (d / "status.json").write_text(
        json.dumps({"stage": "analyzing", "percent": 40, "message": "x", "updated_at": _ago(300)})
    )
    st = client.get(f"/cases/{cid}/status").json()
    assert st["stage"] == "failed" and "interrupted" in st["message"]
    assert client.post(f"/cases/{cid}/reingest").status_code == 200
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "awaiting_impact"
    assert client.get(f"/cases/{cid}/video-info").json()["impact"]["auto_t"] == pytest.approx(5.0, abs=0.2)


def test_fresh_running_status_is_not_stale_and_reingest_needs_failed(case):
    cid = case["case_id"]
    d = store.case_dir(cid)
    (d / "status.json").write_text(
        json.dumps({"stage": "analyzing", "percent": 40, "message": "x", "updated_at": _ago(10)})
    )
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "analyzing"
    assert client.post(f"/cases/{cid}/reingest").status_code == 409


def test_stale_extracting_can_be_reconfirmed(case):
    cid = case["case_id"]
    d = store.case_dir(cid)
    (d / "status.json").write_text(
        json.dumps({"stage": "extracting", "percent": 5, "message": "", "updated_at": _ago(300)})
    )
    assert client.post(f"/cases/{cid}/impact", json={"t": 5.0}).status_code == 200
    assert client.get(f"/cases/{cid}/status").json()["stage"] == "awaiting_calibration"


def test_list_cases_skips_corrupt_case_json(case, caplog):
    bad = store.DATA_DIR / "cases" / "badbadbad000"
    bad.mkdir(parents=True)
    (bad / "case.json").write_text("{not json")
    bad2 = store.DATA_DIR / "cases" / "badbadbad001"
    bad2.mkdir()
    (bad2 / "case.json").write_text('{"case_id": "x"}')
    with caplog.at_level(logging.WARNING):
        r = client.get("/cases")
    assert r.status_code == 200
    ids = [c["case_id"] for c in r.json()]
    assert case["case_id"] in ids and "badbadbad000" not in ids
    assert "badbadbad000" in caplog.text


# ---------------------------------------------------------------- edge cases (docs/edge-cases.md A-07)
def test_unicode_spaces_and_traversal_in_the_upload_filename_are_harmless(clip):
    r = upload(clip, name="../../ünïcode crash (1).MP4")
    assert r.status_code == 201, r.text
    cid = r.json()["case_id"]
    stored = list(store.case_dir(cid).glob("original*"))
    assert [p.name for p in stored] == ["original.mp4"]  # the name only ever contributes a lower-cased extension
    assert stored[0].resolve().parent == store.case_dir(cid).resolve()


# ---------------------------------------------------------------- P0 C-02 / C-05: refused camera setups
def test_rear_facing_and_uninvolved_camera_footage_are_refused_with_clear_messages(clip):
    r = upload(clip, form={**FORM, "camera_facing": "rear"})
    assert r.status_code == 422 and "Rear-facing" in r.json()["detail"]
    r = upload(clip, form={**FORM, "camera_car_involved": "no"})
    assert r.status_code == 422 and "wasn't in the crash" in r.json()["detail"]
    assert upload(clip, form={**FORM, "camera_facing": "front", "camera_car_involved": "yes"}).status_code == 201


# ---------------------------------------------------------------- P0 M-03: concurrent uploads run one at a time
def test_two_simultaneous_uploads_are_queued_and_both_finish(clip, monkeypatch):
    import threading
    import time as _time

    from crashlens import jobs

    from crashlens.pipeline import ingest

    real = ingest._run_ingest
    active, peak, seen_queued = [0], [0], []
    lock = threading.Lock()

    def slow(case_dir, sha):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
        _time.sleep(0.4)
        with lock:
            active[0] -= 1
        return real(case_dir, sha)

    monkeypatch.setattr(ingest, "_run_ingest", slow)
    orig_wait = jobs.on_queued

    def spy(case_dir, ahead):
        seen_queued.append(ahead)
        return orig_wait(case_dir, ahead)

    monkeypatch.setattr(jobs, "on_queued", spy)
    out = []
    ts = [threading.Thread(target=lambda: out.append(upload(clip))) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert [r.status_code for r in out] == [201, 201]
    assert peak[0] == 1, "the two ingests ran at the same time"
    assert seen_queued == [1], "the later upload waited behind exactly one job"
    for r in out:
        assert client.get(f"/cases/{r.json()['case_id']}/status").json()["stage"] == "awaiting_impact"


def test_sqlite_uses_write_ahead_logging():
    from crashlens import db

    with db.connect() as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
