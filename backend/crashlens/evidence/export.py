"""The exported case report (a ZIP built on this machine and handed to the user; nothing is sent anywhere).

report.json + report.md: the verdict, conflicts and corroborations, and every evidence item with its SHA-256.
By default personal data is redacted: names, dates of birth, addresses, licence, plate and citation numbers (the
annotation's personal fields, and the same values wherever they appear in free text), and file names. Photos can
show faces and plates, so they are left out by default; with personal data included they are added as re-encoded
copies with no EXIF or GPS. Originals are never modified."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from . import media, storage
from .models import PERSONAL_FIELDS

REDACTED = "[redacted]"


def _personal_values(ann: dict, kind: str) -> list[str]:
    vals: list[str] = []
    if kind == "police_report":
        vals += [ann.get(k) for k in PERSONAL_FIELDS["police_report"]]
        for u in ann.get("units") or []:
            vals += [u.get(k) for k in PERSONAL_FIELDS["police_unit"]]
        for c in ann.get("charges") or []:
            vals += [c.get(k) for k in PERSONAL_FIELDS["police_charge"]]
    elif kind == "witness":
        vals += [ann.get(k) for k in PERSONAL_FIELDS["witness"]]
    return sorted({str(v) for v in vals if v}, key=len, reverse=True)


def _scrub(text: str | None, values: list[str]) -> str | None:
    if not text:
        return text
    for v in values:
        text = text.replace(v, REDACTED)
    return text


def _redact_annotation(ann: dict, kind: str, values: list[str]) -> dict:
    a = json.loads(json.dumps(ann))
    if kind == "police_report":
        for k in PERSONAL_FIELDS["police_report"]:
            if a.get(k):
                a[k] = REDACTED
        for u in a.get("units") or []:
            for k in PERSONAL_FIELDS["police_unit"]:
                if u.get(k):
                    u[k] = REDACTED
        for c in a.get("charges") or []:
            for k in PERSONAL_FIELDS["police_charge"]:
                if c.get(k):
                    c[k] = REDACTED
        a["narrative"], a["diagram"] = _scrub(a.get("narrative"), values), _scrub(a.get("diagram"), values)
    elif kind == "witness":
        for k in PERSONAL_FIELDS["witness"]:
            if a.get(k):
                a[k] = REDACTED
        a["saw"], a["where"] = _scrub(a.get("saw"), values), _scrub(a.get("where"), values)
        for o in a.get("observations") or []:
            o["detail"] = _scrub(o.get("detail"), values)
    return a


LOCATION_LABEL = {
    "intersection_signal": "intersection with traffic lights",
    "intersection_stop": "intersection with stop signs",
    "multilane_road": "multi-lane road",
    "parking_lot": "parking lot",
}


def _verdict_line(v: dict | None) -> str:
    if not v:
        return "none (the analysis had not finished)"
    if v.get("split") is None:
        return f"{v.get('status')}, no split"
    return f"{v.get('status')}, A {round(v['split']['A'] * 100)} % / B {round(v['split']['B'] * 100)} %"


def build(case_dir: Path, meta: dict, verdict: dict, include_personal: bool) -> bytes:
    listed = storage.items(case_dir)
    all_values: list[str] = []
    for it in listed["items"]:
        if it.get("annotation"):
            all_values += _personal_values(it["annotation"], it["kind"])
    all_values = sorted(set(all_values), key=len, reverse=True)
    evidence: list[dict[str, Any]] = []
    photos: list[tuple[str, bytes]] = []
    for it in listed["items"]:
        e = {
            k: it.get(k)
            for k in ("id", "kind", "mime", "size", "sha256", "received_at", "exif", "time_check", "status_note")
        }
        e["filename"] = it.get("filename") if include_personal else (REDACTED if it.get("filename") else None)
        e["note"] = it.get("note") if include_personal else _scrub(it.get("note"), all_values)
        e["text"] = it.get("text") if include_personal else _scrub(it.get("text"), all_values)
        ann = it.get("annotation")
        e["annotation"] = ann if (include_personal or not ann) else _redact_annotation(ann, it["kind"], all_values)
        evidence.append(e)
        if include_personal and it["kind"] == "photo" and it.get("mime"):
            src = storage.file_path(case_dir, it, preview=True)
            if src is not None and src.is_file():
                photos.append((f"photos/{it['id']}.jpg", media.stripped_jpeg(src)))
    report = {
        "case_id": meta.get("case_id"),
        "evidence_sha256": meta.get("evidence_sha256"),
        "personal_data": "included" if include_personal else "redacted",
        "verdict": {
            k: verdict.get(k)
            for k in (
                "status",
                "split",
                "split_range",
                "confidence_level",
                "confidence_reasons",
                "conflicts",
                "corroborations",
                "video_only",
                "disclaimer",
            )
        }
        | {
            "fired_rules": [
                {
                    k: r.get(k)
                    for k in ("rule_id", "charges", "statute", "contribution", "basis", "basis_note", "explanation")
                }
                for r in verdict.get("fired_rules", [])
            ]
        },
        "crash_time": listed["crash_time"],
        "evidence": evidence,
        "corrections": json.loads((case_dir / "corrections.json").read_text())
        if (case_dir / "corrections.json").is_file()
        else [],
    }
    if not include_personal:
        report = json.loads(_scrub(json.dumps(report), [json.dumps(v)[1:-1] for v in all_values]))
    md = [
        f"# CrashLens case {report['case_id']}",
        "",
        f"Personal data: {report['personal_data']}. Photos: "
        f"{'included without EXIF/GPS' if include_personal else 'not included'}.",
        "",
        "## Evidence",
        "",
        "| Item | Kind | Received | SHA-256 |",
        "|---|---|---|---|",
    ]
    md += [f"| {e['id']} | {e['kind']} | {e['received_at']} | `{e['sha256']}` |" for e in evidence]
    v = report["verdict"]
    md += [
        "",
        "## Verdict",
        "",
        f"Status: {v['status']}; split: {v['split']}; range: {v['split_range']}; confidence: {v['confidence_level']}.",
        "",
    ]
    md += [
        f"- {r['rule_id']} ({r['charges']}): {r['explanation']}"
        + (f" [{r['basis_note']}]" if r.get("basis_note") else "")
        for r in v["fired_rules"]
    ]
    if v.get("conflicts"):
        md += ["", "## Conflicts (the video's value stands unless disputed)", ""]
        md += [
            f"- {c.get('fact_type')} for {c.get('driver')}: evidence says {c.get('evidence_value')}; video: "
            f"{c.get('video_value')}"
            for c in v["conflicts"]
        ]
    if report["corrections"]:
        md += ["", "## Corrections", "", "Changes the user made after the analysis; each re-ran the reconstruction.",
               ""]
        for c in report["corrections"]:
            if c.get("kind") == "location_type":
                old, new = (LOCATION_LABEL.get(c[k], c[k]) for k in ("old", "new"))
                before = _verdict_line(c.get("before"))
                md.append(f"- Location type: {old} → {new} ({c.get('at')}); verdict before: {before}")
            elif c.get("kind") == "lanes_per_dir":
                before = _verdict_line(c.get("before"))
                change = f"{c.get('old')} → {c.get('new')}"
                md.append(f"- Lanes each way: {change} ({c.get('at')}); verdict before: {before}")
    md += ["", f"_{v.get('disclaimer') or ''}_", ""]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("report.json", json.dumps(report, indent=1))
        z.writestr("report.md", "\n".join(md))
        for name, data in photos:
            z.writestr(name, data)
    return buf.getvalue()
