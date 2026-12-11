"""External evidence -> facts -> verdict. Video facts stay primary: evidence fills what the video can't measure,
corroborates it, or is shown as a conflict; it never silently overrides a measurement.

The video side is the bundled demo case (B turns left across A on green, A 6 mph over the limit, contact A front /
B right side), copied into the test's data directory. Evidence is synthetic (tests/evidence_fixtures.py)."""

import json
import secrets
import shutil

import pytest
from fastapi.testclient import TestClient

from crashlens import store
from crashlens.api import app
from evidence_fixtures import sample_cr3_pdf, sample_jpeg

client = TestClient(app)
DEMO = store.FIXTURES_DIR / "demo-left-turn"


def _case(drop: tuple[str, ...] = (), recon: bool = False, **meta_update) -> str:
    """The demo case under a new id, without the video facts listed in `drop` (fact ids)."""
    cid = "ev-" + secrets.token_hex(3)
    d = store.DATA_DIR / "cases" / cid
    shutil.copytree(DEMO, d)
    meta = json.loads((d / "case.json").read_text())
    (d / "case.json").write_text(json.dumps({**meta, "case_id": cid, **meta_update}))
    facts = [f for f in json.loads((d / "facts.json").read_text()) if f["id"] not in drop]
    (d / "facts.json").write_text(json.dumps(facts))
    if recon:
        (d / "recon.json").write_text(json.dumps({"confidence": 0.85}))
    return cid


def _item(cid, kind, data, mime, name="x"):
    r = client.post(f"/cases/{cid}/evidence", data={"kind": kind}, files={"file": (name, data, mime)})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _annotate(cid, item, body, status=200):
    r = client.put(f"/cases/{cid}/evidence/{item}/annotation", json=body)
    assert r.status_code == status, r.text
    return r.json()


def _report(cid, units, charges=(), **kw):
    item = _item(cid, "police_report", sample_cr3_pdf(charge_unit=None) + secrets.token_bytes(4), "application/pdf")
    _annotate(cid, item, {"units": units, "charges": list(charges), **kw})
    return item


def _verdict(cid):
    return client.get(f"/cases/{cid}/verdict").json()


def _split_b(v):
    return None if v["split"] is None else round(v["split"]["B"], 4)


def test_a_police_report_that_agrees_with_the_video_corroborates_it_and_changes_nothing():
    cid = _case()
    before = _verdict(cid)
    item = _report(cid, [{"unit": 1, "vehicle": "B", "contributing": [37]}, {"unit": 2, "vehicle": "A"}])
    after = _verdict(cid)
    assert _split_b(after) == _split_b(before)
    assert after["conflicts"] == []
    c = next(x for x in after["corroborations"] if x["rule_id"] == "left_turn_yield")
    assert c["driver"] == "B" and c["evidence_id"] == item and c["source"] == "police_report"
    assert next(r for r in after["fired_rules"] if r["rule_id"] == "left_turn_yield")["basis"] == "video"


def test_a_police_report_that_contradicts_the_video_is_a_conflict_and_the_video_stays():
    cid = _case()
    before = _verdict(cid)
    _report(cid, [{"unit": 1, "vehicle": "A", "contributing": [37]}, {"unit": 2, "vehicle": "B"}])
    after = _verdict(cid)
    assert _split_b(after) == _split_b(before)  # the video value stays
    c = next(x for x in after["conflicts"] if x["rule_id"] == "left_turn_yield" and x["driver"] == "A")
    assert "Failed to Yield ROW - Turning Left" in c["evidence_value"] and c["video_value"]  # both values shown
    assert not any(r["rule_id"] == "left_turn_yield" and r["charges"] == "A" for r in after["fired_rules"])


def test_a_report_naming_the_wrong_unit_is_flagged_as_a_possible_unit_swap():
    cid = _case()
    _report(cid, [{"unit": 1, "vehicle": "A", "contributing": [37]}, {"unit": 2, "vehicle": "B"}])
    c = next(x for x in _verdict(cid)["conflicts"] if x["driver"] == "A")
    assert "unit" in c["hint"].lower() and "B" in c["hint"]  # the finding fits the other vehicle in the video


def test_unit_mapping_and_codes_are_validated():
    cid = _case()
    item = _item(cid, "police_report", sample_cr3_pdf(), "application/pdf")
    two_a = {"units": [{"unit": 1, "vehicle": "A"}, {"unit": 2, "vehicle": "A"}]}
    assert client.put(f"/cases/{cid}/evidence/{item}/annotation", json=two_a).status_code == 422
    ghost = {"units": [{"unit": 1, "vehicle": "A"}], "charges": [{"unit": 3, "charge": "X"}]}
    assert client.put(f"/cases/{cid}/evidence/{item}/annotation", json=ghost).status_code == 422
    bad_code = {"units": [{"unit": 1, "vehicle": "A", "contributing": [72]}]}  # 72 isn't on the 2023 code sheet
    assert client.put(f"/cases/{cid}/evidence/{item}/annotation", json=bad_code).status_code == 422
    photo = _item(cid, "photo", sample_jpeg(), "image/jpeg")
    assert (
        client.put(f"/cases/{cid}/evidence/{photo}/annotation", json=two_a).status_code == 422
    )  # wrong form for a photo


def test_a_citation_to_the_camera_car_is_labelled_and_fills_only_what_the_video_lacks():
    cid = _case(drop=("F1",))  # no posted limit known: the video can't judge A's speed
    before = _verdict(cid)
    assert not any(r["rule_id"] == "unsafe_speed" for r in before["fired_rules"])
    _report(
        cid,
        [{"unit": 1, "vehicle": "A"}, {"unit": 2, "vehicle": "B"}],
        charges=[{"unit": 1, "charge": "SPEEDING TRC 545.351", "citation_number": "SAMPLE-1"}],
    )
    after = _verdict(cid)
    r = next(r for r in after["fired_rules"] if r["rule_id"] == "unsafe_speed")
    assert r["charges"] == "A" and r["basis"] == "evidence"
    assert "based on police report, not measured from video" in r["basis_note"]
    assert "a citation is not a civil fault finding" in r["basis_note"]
    f = next(f for f in after["facts"] if f["id"] in r["fact_ids"])
    assert f["source"] == "police_report" and f["confidence"] == 0.8
    assert after["split"]["A"] > before["split"]["A"]


def test_a_sign_photo_fills_a_signage_fact_the_video_lacked():
    cid = _case(drop=("F1",))
    photo = _item(cid, "photo", sample_jpeg(), "image/jpeg")
    _annotate(
        cid,
        photo,
        {
            "tags": [
                {"tag": "sign", "sign": "speed_limit", "governs": "A", "speed_mph": 35},
                {"tag": "sign", "sign": "left_turn_yield_on_green", "governs": "B"},
            ]
        },
    )
    v = _verdict(cid)
    lim = next(f for f in v["facts"] if f["type"] == "speed_over_limit" and f["actor"] == "A")
    assert lim["source"] == "photo" and lim["value"]["limit_mph"] == 35 and lim["confidence"] == 0.7
    assert lim["evidence"]["evidence_id"] == photo and "not measured from video" in lim["evidence"]["label"]
    tc = next(f for f in v["facts"] if f["type"] == "traffic_control" and f["actor"] == "B")
    assert tc["value"]["control"] == "left_turn_yield_on_green" and tc["source"] == "photo"
    r = next(r for r in v["fired_rules"] if r["rule_id"] == "unsafe_speed")
    assert r["basis"] == "evidence" and "photo" in r["basis_note"]


def test_a_sign_photo_never_replaces_a_measured_value():
    cid = _case()  # the video knows the limit (35, entered by the user) and A's speed
    photo = _item(cid, "photo", sample_jpeg(), "image/jpeg")
    _annotate(cid, photo, {"tags": [{"tag": "sign", "sign": "speed_limit", "governs": "A", "speed_mph": 45}]})
    v = _verdict(cid)
    lim = [f for f in v["facts"] if f["type"] == "speed_over_limit" and f["actor"] == "A"]
    assert len(lim) == 1 and lim[0]["source"] == "video"
    assert any(c["fact_type"] == "speed_over_limit" for c in v["conflicts"])


def test_a_damage_photo_corroborates_or_contradicts_the_video_contact_point():
    cid = _case()
    good = _item(cid, "photo", sample_jpeg(shade=30), "image/jpeg")
    _annotate(
        cid,
        good,
        {
            "tags": [
                {"tag": "damage", "vehicle": "A", "zone": "front_left"},
                {"tag": "damage", "vehicle": "B", "zone": "right_side"},
            ]
        },
    )
    v = _verdict(cid)
    assert {(c["driver"], c["fact_type"]) for c in v["corroborations"]} >= {
        ("A", "contact_point"),
        ("B", "contact_point"),
    }
    assert not any(c["fact_type"] == "contact_point" for c in v["conflicts"])
    bad = _item(cid, "photo", sample_jpeg(shade=31), "image/jpeg")
    _annotate(cid, bad, {"tags": [{"tag": "damage", "vehicle": "A", "zone": "rear"}]})
    c = next(c for c in _verdict(cid)["conflicts"] if c["fact_type"] == "contact_point")
    assert c["driver"] == "A" and c["evidence_value"] == "rear" and c["video_value"] == "front"


def test_evidence_alone_never_makes_a_hard_split():
    cid = _case(drop=("F2", "F3", "F4"))  # no left turn measured, and B's light not seen
    assert _verdict(cid)["status"] == "insufficient_evidence"
    r = client.post(f"/cases/{cid}/evidence", data={"kind": "witness", "text": "SAMPLE: B ran the red light."})
    _annotate(cid, r.json()["id"], {"where": "corner", "observations": [{"vehicle": "B", "action": "ran_red_light"}]})
    _report(cid, [{"unit": 1, "vehicle": "B", "contributing": [15]}, {"unit": 2, "vehicle": "A"}])
    v = _verdict(cid)
    assert v["status"] == "ok" and any(
        r["rule_id"] == "red_light" and r["basis"] == "evidence" for r in v["fired_rules"]
    )
    assert v["confidence_level"] == "low"
    assert v["split_range"]["B"][0] <= 0.5 < v["split_range"]["B"][1]  # never 100/0 with a zero-width range
    assert any("outside evidence" in x for x in v["confidence_reasons"])
    assert v["video_only"]["status"] == "insufficient_evidence"


def test_deleting_evidence_recalculates_the_split():
    cid = _case(drop=("F1",))
    base = _verdict(cid)
    item = _report(cid, [{"unit": 1, "vehicle": "A"}], charges=[{"unit": 1, "charge": "UNSAFE SPEED 545.351"}])
    assert _split_b(_verdict(cid)) != _split_b(base)
    assert client.delete(f"/cases/{cid}/evidence/{item}", params={"confirm": "true"}).status_code == 200
    assert _split_b(_verdict(cid)) == _split_b(base)


def test_a_wet_road_photo_feeds_the_stopping_distance():
    cid = _case(recon=True, surface=None)  # reconstructed, no surface entered: facts re-derived with the photo's
    dry = next(f for f in _verdict(cid)["facts"] if f["type"] == "could_avoid" and f["actor"] == "A")
    photo = _item(cid, "photo", sample_jpeg(), "image/jpeg")
    _annotate(cid, photo, {"tags": [{"tag": "road", "condition": "wet"}]})
    v = _verdict(cid)
    wet = next(f for f in v["facts"] if f["type"] == "could_avoid" and f["actor"] == "A")
    assert wet["value"]["stop_distance_m"] > dry["value"]["stop_distance_m"]
    assert photo in wet["evidence"]["method"] and any(f["type"] == "road_condition" for f in v["facts"])


def test_a_confirmed_police_report_gives_the_crash_time_for_photo_exif_checks():
    cid = _case()
    photo = _item(cid, "photo", sample_jpeg("2026:11:24 09:00:00"), "image/jpeg")
    _report(cid, [{"unit": 1, "vehicle": "A"}], crash_time="2026-11-20T08:15:00")
    it = next(i for i in client.get(f"/cases/{cid}/evidence").json()["items"] if i["id"] == photo)
    assert it["time_check"]["status"] == "mismatch" and it["time_check"]["crash_time_source"] == "police_report"


def test_a_road_photo_disagreeing_with_the_users_surface_is_a_conflict():
    cid = _case(recon=True)  # the user entered "dry"
    photo = _item(cid, "photo", sample_jpeg(), "image/jpeg")
    _annotate(cid, photo, {"tags": [{"tag": "road", "condition": "wet"}]})
    c = next(c for c in _verdict(cid)["conflicts"] if c["fact_type"] == "road_condition")
    assert c["evidence_value"] == "wet" and "dry" in c["video_value"]


def test_the_user_can_dispute_a_video_fact_with_a_police_report_through_the_dispute_flow():
    cid = _case()
    item = _report(cid, [{"unit": 1, "vehicle": "B", "contributing": [15]}, {"unit": 2, "vehicle": "A"}])
    sha = next(i for i in client.get(f"/cases/{cid}/evidence").json()["items"] if i["id"] == item)["sha256"]
    # the video read B's light as green (F4, 0.47 in real cases; this fixture's confidence below)
    f4 = next(f for f in _verdict(cid)["facts"] if f["id"] == "F4")
    r = client.post(
        f"/cases/{cid}/disputes",
        json={
            "fact_id": "F4",
            "new_value": {"signal_state": "red"},
            "evidence_type": "police_report",
            "evidence_sha256": sha,
        },
    )
    assert r.status_code == 200, r.text
    d = r.json()["dispute"]
    assert d["evidence_confidence"] == 0.75 and d["evidence_sha256"] == sha
    assert d["outcome"] == ("flipped" if 0.75 > f4["confidence"] else "contested")  # the existing confidence-weighing
