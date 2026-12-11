"""Pre-filling the police report form from the report's own text (PDF text layer or on-device OCR). Suggestions only:
nothing is applied until the user confirms every field. Fixtures are synthetic (SAMPLE: NOT A REAL REPORT)."""

import io
import json
import secrets
import shutil

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from crashlens import store
from crashlens.api import app
from crashlens.pipeline import overlay
from evidence_fixtures import REPORT_MARK, sample_cr3_pdf

client = TestClient(app)


def _case() -> str:
    cid = "pf-" + secrets.token_hex(3)
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(store.FIXTURES_DIR / "demo-left-turn", d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid}))
    return cid


def _upload(cid, data, mime, name):
    r = client.post(f"/cases/{cid}/evidence", data={"kind": "police_report"}, files={"file": (name, data, mime)})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_prefill_from_a_pdf_text_layer_suggests_fields_but_applies_nothing():
    cid = _case()
    before = client.get(f"/cases/{cid}/verdict").json()
    item = _upload(cid, sample_cr3_pdf(), "application/pdf", "report.pdf")
    r = client.post(f"/cases/{cid}/evidence/{item}/prefill")
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["text_source"] == "pdf_text_layer" and REPORT_MARK in p["text"]
    draft = p["draft"]
    assert [u["unit"] for u in draft["units"]] == [1, 2]
    assert draft["units"][0]["contributing"] == [37] and draft["units"][1]["contributing"] == []
    assert draft["units"][0]["vehicle"] is None  # mapping a unit to A or B is always the user's
    assert draft["charges"][0]["unit"] == 1 and "545.152" in draft["charges"][0]["charge"]
    assert (draft["weather"], draft["light"], draft["surface"]) == (1, 1, 1)
    assert draft["crash_time"] == "2026-11-20T08:15:00"
    assert "TURNED LEFT" in draft["narrative"] and "northbound" in draft["diagram"]
    assert draft["units"][0]["driver_name"] == "DOE, JANE Q"  # extracted, but personal: redacted on export
    fields = {f["path"]: f for f in p["fields"]}
    assert fields["units[0].contributing"]["snippet"].startswith("Contributing Factors Unit 1")
    assert all(f["confirmed"] is False for f in p["fields"])
    # never auto-applied: no annotation, same verdict
    it = next(i for i in client.get(f"/cases/{cid}/evidence").json()["items"] if i["id"] == item)
    assert it["annotation"] is None
    assert client.get(f"/cases/{cid}/verdict").json()["split"] == before["split"]


@pytest.mark.skipif(not overlay.available(), reason="on-device OCR (Apple Vision)")
def test_prefill_from_a_photo_of_a_report_uses_on_device_ocr():
    cid = _case()
    img = Image.new("RGB", (1400, 420), "white")
    font = ImageFont.load_default(size=34)
    draw = ImageDraw.Draw(img)
    for k, line in enumerate(
        [
            REPORT_MARK,
            "Contributing Factors Unit 1: 44",
            "Weather Cond: 3   Surface Condition: 2",
            "Crash Date: 11/20/2026   Crash Time: 0815",
        ]
    ):
        draw.text((30, 30 + 90 * k), line, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    item = _upload(cid, buf.getvalue(), "image/png", "report.png")
    p = client.post(f"/cases/{cid}/evidence/{item}/prefill").json()
    assert p["text_source"] == "ocr"
    assert p["draft"]["units"][0]["contributing"] == [44]
    assert (p["draft"]["weather"], p["draft"]["surface"]) == (3, 2)
    assert p["draft"]["crash_time"] == "2026-11-20T08:15:00"


def test_prefill_is_only_for_police_reports():
    cid = _case()
    r = client.post(f"/cases/{cid}/evidence", data={"kind": "witness", "text": "SAMPLE statement"})
    assert client.post(f"/cases/{cid}/evidence/{r.json()['id']}/prefill").status_code == 422
