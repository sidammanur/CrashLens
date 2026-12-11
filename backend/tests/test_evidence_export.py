"""The exported report: every evidence item listed with its SHA-256; personal data redacted unless the user includes
it; no EXIF or GPS in any exported photo. Fixtures are synthetic."""

import io
import json
import secrets
import shutil
import zipfile

from fastapi.testclient import TestClient
from PIL import Image

from crashlens import store
from crashlens.api import app
from evidence_fixtures import sample_cr3_pdf, sample_jpeg

client = TestClient(app)
PERSONAL = [
    "DOE, JANE Q",
    "01/02/1980",
    "1 SAMPLE ST, NOWHERE TX",
    "SAMPLE1",
    "00000001",
    "SAMPLE-0001",
    "Officer Sample",
    "Pat Witness",
    "my_name_photo.jpg",
]


def _case_with_evidence():
    cid = "ex-" + secrets.token_hex(3)
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(store.FIXTURES_DIR / "demo-left-turn", d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid}))
    rep = client.post(
        f"/cases/{cid}/evidence",
        data={"kind": "police_report"},
        files={"file": ("report.pdf", sample_cr3_pdf(), "application/pdf")},
    ).json()
    client.put(
        f"/cases/{cid}/evidence/{rep['id']}/annotation",
        json={
            "units": [
                {
                    "unit": 1,
                    "vehicle": "B",
                    "contributing": [37],
                    "driver_name": "DOE, JANE Q",
                    "driver_dob": "01/02/1980",
                    "driver_address": "1 SAMPLE ST, NOWHERE TX",
                    "plate": "SAMPLE1",
                    "driver_license": "00000001",
                },
                {"unit": 2, "vehicle": "A"},
            ],
            "charges": [{"unit": 1, "charge": "FTYROW TURNING LEFT TRC 545.152", "citation_number": "SAMPLE-0001"}],
            "narrative": "UNIT 1 (DOE, JANE Q, plate SAMPLE1) TURNED LEFT. (SAMPLE TEXT)",
            "investigator": "Officer Sample",
        },
    )
    photo = client.post(
        f"/cases/{cid}/evidence",
        data={"kind": "photo"},
        files={"file": ("my_name_photo.jpg", sample_jpeg("2026:11:20 08:20:00", gps=True), "image/jpeg")},
    ).json()
    client.put(
        f"/cases/{cid}/evidence/{photo['id']}/annotation",
        json={"tags": [{"tag": "damage", "vehicle": "A", "zone": "front"}]},
    )
    wit = client.post(
        f"/cases/{cid}/evidence", data={"kind": "witness", "text": "I am Pat Witness. B turned left (SAMPLE)."}
    ).json()
    client.put(
        f"/cases/{cid}/evidence/{wit['id']}/annotation",
        json={"where": "corner", "name": "Pat Witness", "observations": [{"vehicle": "B", "action": "turned_left"}]},
    )
    return cid, [rep, photo, wit]


def _zip(cid, **params):
    r = client.get(f"/cases/{cid}/export", params=params)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip", r.text
    return zipfile.ZipFile(io.BytesIO(r.content))


def test_export_redacts_personal_data_by_default_and_lists_every_item_with_its_hash():
    cid, items = _case_with_evidence()
    z = _zip(cid)
    blob = b"".join(z.read(n) for n in z.namelist())
    for s in PERSONAL:
        assert s.encode() not in blob, s
    rep = json.loads(z.read("report.json"))
    assert rep["personal_data"] == "redacted"
    assert {e["sha256"] for e in rep["evidence"]} == {i["sha256"] for i in items}
    md = z.read("report.md").decode()
    assert all(i["sha256"] in md for i in items)
    assert not any(n.startswith("photos/") for n in z.namelist())  # photos can show faces and plates: opt-in
    unit = rep["evidence"][0]["annotation"]["units"][0]
    assert unit["driver_name"] == "[redacted]" and unit["contributing"] == [37]
    assert "[redacted]" in rep["evidence"][0]["annotation"]["narrative"]
    assert rep["verdict"]["split"] is not None and "conflicts" in rep["verdict"]


def test_export_with_personal_data_includes_it_but_never_exif_or_gps():
    cid, items = _case_with_evidence()
    z = _zip(cid, include_personal="true")
    rep = json.loads(z.read("report.json"))
    assert rep["personal_data"] == "included"
    assert rep["evidence"][0]["annotation"]["units"][0]["driver_name"] == "DOE, JANE Q"
    photos = [n for n in z.namelist() if n.startswith("photos/")]
    assert len(photos) == 1
    with Image.open(io.BytesIO(z.read(photos[0]))) as im:
        ex = im.getexif()
        assert len(ex) == 0 and not ex.get_ifd(0x8825) and "exif" not in im.info  # no EXIF, no GPS
    assert rep["evidence"][1]["exif"]["gps"] is True  # the original had GPS; only the copy is clean
