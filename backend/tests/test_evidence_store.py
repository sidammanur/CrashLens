"""External evidence: storage, integrity and limits (police reports, photos, witness statements, videos, documents).

Every fixture is synthetic (tests/evidence_fixtures.py): never a real document or photo."""

import hashlib
import sys

import pytest
from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app
from crashlens.evidence import storage as ev
from evidence_fixtures import PHOTO_MARK, sample_cr3_pdf, sample_heic, sample_jpeg, sample_png
from synth import make_video

client = TestClient(app)


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    return make_video(tmp_path_factory.mktemp("clips") / "crash.mp4")


@pytest.fixture
def case(clip) -> str:
    r = client.post(
        "/cases",
        data={"location_type": "intersection_signal"},
        files={"video": ("c.mp4", clip.read_bytes(), "video/mp4")},
    )
    return r.json()["case_id"]


def _add(case, kind, name, data, mime="application/octet-stream", note=None, text=None):
    files = {"file": (name, data, mime)} if data is not None else None
    form = {"kind": kind, **({"note": note} if note else {}), **({"text": text} if text else {})}
    return client.post(f"/cases/{case}/evidence", data=form, files=files)


def test_upload_hashes_the_file_with_sha256_and_stamps_when_it_was_received(case):
    pdf = sample_cr3_pdf()
    r = _add(case, "police_report", "report.pdf", pdf, "application/pdf", note="from the officer")
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["sha256"] == hashlib.sha256(pdf).hexdigest()
    assert item["received_at"].endswith("Z") and item["mime"] == "application/pdf" and item["size"] == len(pdf)
    assert item["note"] == "from the officer" and item["kind"] == "police_report"
    d = store.DATA_DIR / "cases" / case / "evidence" / item["id"]
    assert (d / "original.pdf").read_bytes() == pdf  # inside the case folder (gitignored backend/data/)
    listed = client.get(f"/cases/{case}/evidence").json()
    assert [(i["id"], i["sha256"]) for i in listed["items"]] == [(item["id"], item["sha256"])]
    assert client.get(f"/cases/{case}/evidence/{item['id']}/file").content == pdf


@pytest.mark.skipif(sys.platform != "darwin", reason="HEIC via macOS ImageIO")
def test_heic_is_kept_as_uploaded_and_converted_to_jpeg_for_display(case, tmp_path):
    heic = sample_heic(tmp_path)
    r = _add(case, "photo", "IMG_0001.HEIC", heic, "image/heic")
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["mime"] == "image/heic" and item["sha256"] == hashlib.sha256(heic).hexdigest()
    assert client.get(f"/cases/{case}/evidence/{item['id']}/file").content == heic  # the original, unchanged
    prev = client.get(f"/cases/{case}/evidence/{item['id']}/preview")
    assert (
        prev.status_code == 200 and prev.headers["content-type"] == "image/jpeg" and prev.content[:3] == b"\xff\xd8\xff"
    )


def test_a_wrong_file_type_is_refused_by_its_content_not_its_name(case):
    assert _add(case, "photo", "photo.jpg", b"MZ\x90\x00 not an image", "image/jpeg").status_code == 415
    assert (
        _add(case, "photo", "report.pdf", sample_cr3_pdf(), "application/pdf").status_code == 415
    )  # a PDF isn't a photo
    assert _add(case, "nonsense", "a.jpg", sample_jpeg()).status_code == 422
    assert client.get(f"/cases/{case}/evidence").json()["items"] == []


def test_an_oversized_file_and_a_full_case_are_refused(case, monkeypatch):
    monkeypatch.setattr(ev, "MAX_FILE_BYTES", 2000)
    assert _add(case, "photo", "big.png", sample_png() + b"\0" * 3000, "image/png").status_code == 413
    monkeypatch.setattr(ev, "MAX_FILE_BYTES", 10**7)
    first = sample_jpeg(shade=100)
    monkeypatch.setattr(ev, "MAX_CASE_BYTES", len(first) + 10)
    assert _add(case, "photo", "a.jpg", first, "image/jpeg").status_code == 201
    assert _add(case, "photo", "b.jpg", sample_jpeg(shade=200), "image/jpeg").status_code == 413


def test_the_same_file_twice_is_a_duplicate(case):
    jpg = sample_jpeg()
    first = _add(case, "photo", "a.jpg", jpg, "image/jpeg").json()
    r = _add(case, "photo", "copy.jpg", jpg, "image/jpeg")
    assert r.status_code == 409 and first["id"] in r.json()["detail"]
    assert len(client.get(f"/cases/{case}/evidence").json()["items"]) == 1


def test_exif_time_is_compared_with_the_crash_time_and_flagged_over_24_h(case):
    far = _add(case, "photo", "far.jpg", sample_jpeg("2026:11:10 08:15:00", shade=60), "image/jpeg").json()
    near = _add(case, "photo", "near.jpg", sample_jpeg("2026:11:20 18:00:00", shade=61), "image/jpeg").json()
    none = _add(case, "photo", "none.jpg", sample_jpeg(shade=62), "image/jpeg").json()
    assert far["exif"]["taken_at"] == "2026-11-10T08:15:00" and none["exif"]["taken_at"] is None
    items = {i["id"]: i for i in client.get(f"/cases/{case}/evidence").json()["items"]}
    assert items[far["id"]]["time_check"]["status"] == "no_crash_time"  # nothing to compare with yet
    assert (
        client.put(f"/cases/{case}/evidence-crash-time", json={"crash_time": "2026-11-20T08:15:00"}).status_code == 200
    )
    items = {i["id"]: i for i in client.get(f"/cases/{case}/evidence").json()["items"]}
    assert items[far["id"]]["time_check"] == {
        "status": "mismatch",
        "hours_from_crash": -240.0,
        "crash_time_source": "user",
    }
    assert items[near["id"]]["time_check"]["status"] == "ok"
    assert items[none["id"]]["time_check"]["status"] == "no_exif_time"


def test_a_witness_statement_can_be_typed_without_a_file(case):
    r = _add(
        case, "witness", None, None, text="I was at the bus stop. The red pickup turned left in front of the blue car."
    )
    assert r.status_code == 201, r.text
    assert r.json()["text"].startswith("I was at the bus stop") and r.json()["sha256"]  # hash of the text
    assert _add(case, "photo", None, None).status_code == 422  # every other kind needs a file


def test_a_second_video_is_stored_and_listed_but_not_analysed(case, clip):
    r = _add(case, "video", "other_angle.mp4", clip.read_bytes(), "video/mp4")
    assert r.status_code == 201, r.text
    assert "not analysed" in r.json()["status_note"]


def test_deleting_needs_confirmation_and_removes_the_files(case):
    item = _add(case, "photo", "a.jpg", sample_jpeg(), "image/jpeg").json()
    assert client.delete(f"/cases/{case}/evidence/{item['id']}").status_code == 400
    assert client.delete(f"/cases/{case}/evidence/{item['id']}", params={"confirm": "true"}).status_code == 200
    assert client.get(f"/cases/{case}/evidence").json()["items"] == []
    assert not (store.DATA_DIR / "cases" / case / "evidence" / item["id"]).exists()


def test_fixtures_are_marked_as_samples():
    assert PHOTO_MARK == "SAMPLE: NOT A REAL PHOTO"
    assert b"SAMPLE: NOT A REAL REPORT" in sample_cr3_pdf()


def test_the_cr3_code_lists_are_served_with_their_source():
    r = client.get("/evidence/cr3-codes").json()
    assert r["factors"]["37"] == "Failed to Yield ROW - Turning Left" and r["surface"]["2"] == "Wet"
    assert "CR-3CS 4/1/2023" in r["source"] and r["factor_rule"]["37"] == "left_turn_yield"


def test_a_bundled_sample_case_is_read_only_so_nothing_is_written_into_the_repository():
    from crashlens.evidence import storage

    r = client.post(
        "/cases/demo-left-turn/evidence", data={"kind": "photo"}, files={"file": ("a.jpg", sample_jpeg(), "image/jpeg")}
    )
    assert r.status_code == 409 and "sample" in r.json()["detail"].lower()
    assert not (store.FIXTURES_DIR / "demo-left-turn" / "evidence").exists()
    assert (
        client.put("/cases/demo-left-turn/evidence-crash-time", json={"crash_time": "2026-11-20T08:15:00"}).status_code
        == 409
    )
    assert storage.items(store.FIXTURES_DIR / "demo-left-turn")["items"] == []
