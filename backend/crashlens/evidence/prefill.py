"""Pre-fill the police report form from the report's own text: the PDF's text layer (macOS PDFKit) or, for a photo or
scan, on-device OCR (Apple Vision, the same reader as the dashcam overlay). Suggestions only: every field comes with
the text it was read from and confirmed=False, and nothing is saved until the user confirms the form.

The parser looks for the CR-3's field labels (CR-100 v29.0: UNIT NUM., CONTRIBUTING, CHARGE, CITATION/REFERENCE NUM.,
WEATHER COND., LIGHT COND., SURFACE CONDITION, INVESTIGATORS NARRATIVE, FIELD DIAGRAM, NAME, DOB, ADDRESS, LP NUM.,
DL/ID NUM.). Real reports vary in layout; whatever it can't find stays empty for the user to fill in."""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

from . import cr3, media

_NUM = r"(\d{1,2})"


def _pdf_text_pypdf(path: Path) -> tuple[str, str]:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        raw = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    except (PdfReadError, OSError, ValueError):
        return "", "none"
    # pypdf keeps the PDF's runs of spaces; PDFKit collapses them. Collapsed, both readers give the same text.
    text = "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in raw.splitlines())
    if text.strip():
        return text, "pdf_text_layer"
    return "", "none"  # a scanned PDF without a text layer: OCR of PDF pages isn't done


def extract_text(path: Path, mime: str, preview: Path | None = None) -> tuple[str, str]:
    """(text, source): "pdf_text_layer", "ocr" or "none"."""
    if mime == media.PDF and sys.platform == "darwin":
        from Foundation import NSURL
        from Quartz import PDFDocument

        doc = PDFDocument.alloc().initWithURL_(NSURL.fileURLWithPath_(str(path)))
        text = str(doc.string() or "") if doc is not None else ""
        if text.strip():
            return text, "pdf_text_layer"
        return "", "none"  # a scanned PDF without a text layer: OCR of PDF pages isn't done
    if mime == media.PDF:  # Linux, Windows: pypdf (BSD-3-Clause)
        return _pdf_text_pypdf(path)
    if mime in (media.JPEG, media.PNG, media.HEIC):
        from ..pipeline import overlay

        if not overlay.available():
            return "", "none"
        import cv2

        img = cv2.imread(str(preview or path))
        if img is None:
            return "", "none"
        boxes = sorted(overlay.recognize(img), key=lambda b: (round(b.y / max(b.h, 1.0)), b.x))
        lines: list[list] = []
        for b in boxes:  # group boxes on the same text line
            if lines and abs(lines[-1][0].y - b.y) < 0.6 * max(b.h, 1.0):
                lines[-1].append(b)
            else:
                lines.append([b])
        return "\n".join(" ".join(x.text for x in sorted(ln, key=lambda x: x.x)) for ln in lines), "ocr"
    return "", "none"


def _codes(s: str) -> list[int]:
    return [int(c) for c in re.findall(r"\b\d{1,2}\b", s) if int(c) in cr3.FACTORS]


def suggest(text: str) -> tuple[dict, list[dict]]:
    """(draft form, fields): fields = [{"path", "value", "snippet", "confirmed": False}]."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    fields: list[dict] = []
    units: dict[int, dict] = {}
    draft: dict = {
        "units": [],
        "charges": [],
        "narrative": "",
        "diagram": "",
        "weather": None,
        "light": None,
        "surface": None,
        "crash_time": None,
    }

    def unit(n: int) -> dict:
        return units.setdefault(n, {"unit": n, "vehicle": None, "contributing": [], "may_have_contributed": []})

    def note(path: str, value, snippet: str) -> None:
        fields.append({"path": path, "value": value, "snippet": snippet[:200], "confirmed": False})

    date = time = None
    for ln in lines:
        if m := re.search(r"Contributing Factors?\s+Unit\s*" + _NUM + r"\s*:?\s*(.*)$", ln, re.I):
            u = unit(int(m.group(1)))
            u["contributing"] = _codes(m.group(2))
            note(f"unit:{u['unit']}.contributing", u["contributing"], ln)
            continue
        if m := re.search(r"May Have (?:Cntrb\.?|Contributed)\s+Unit\s*" + _NUM + r"\s*:?\s*(.*)$", ln, re.I):
            u = unit(int(m.group(1)))
            u["may_have_contributed"] = _codes(m.group(2))
            note(f"unit:{u['unit']}.may_have_contributed", u["may_have_contributed"], ln)
            continue
        if m := re.search(
            r"Charges?\s+Unit\s*" + _NUM + r"\s*:?\s*(.*?)(?:\s+Citation/Reference Num\.?\s*:?\s*(\S+))?$", ln, re.I
        ):
            unit(int(m.group(1)))
            ch = {"unit": int(m.group(1)), "charge": m.group(2).strip(), "citation_number": m.group(3)}
            draft["charges"].append(ch)
            note(f"charges[{len(draft['charges']) - 1}]", ch, ln)
            continue
        if m := re.match(r"Unit\s*" + _NUM + r"\s+(.*)$", ln, re.I):
            u, rest = unit(int(m.group(1))), m.group(2)
            for key, pat in (
                ("veh_year", r"Veh Year:\s*(\d{4})"),
                ("veh_make", r"Make:\s*(\S+)"),
                ("veh_model", r"Model:\s*(\S+)"),
                ("veh_color", r"Color:\s*(\S+)"),
                ("plate", r"LP Num\.?:\s*(\S+)"),
                ("driver_name", r"(?:Driver )?Name:\s*(.+?)\s+DOB:"),
                ("driver_dob", r"DOB:\s*(\S+)"),
                ("driver_address", r"Address:\s*(.+)$"),
                ("driver_license", r"DL/ID Num\.?:\s*(\S+)"),
            ):
                if mm := re.search(pat, rest, re.I):
                    u[key] = mm.group(1).strip()
                    note(f"unit:{u['unit']}.{key}", u[key], ln)
            continue
        for key, label, codes in (
            ("weather", r"Weather Cond\.?", cr3.WEATHER),
            ("light", r"Light Cond\.?", cr3.LIGHT),
            ("surface", r"Surface Condition", cr3.SURFACE),
        ):
            if (m := re.search(label + r"\s*:?\s*(\d{1,2})\b", ln, re.I)) and int(m.group(1)) in codes:
                draft[key] = int(m.group(1))
                note(key, draft[key], ln)
        if m := re.search(r"Crash Date:\s*(\d{1,2})/(\d{1,2})/(\d{4})", ln, re.I):
            date = (int(m.group(3)), int(m.group(1)), int(m.group(2)))
            date_line = ln
        if m := re.search(r"Crash Time:\s*(\d{2})(\d{2})\b", ln, re.I):
            time = (int(m.group(1)), int(m.group(2)))
        if m := re.search(r"Investigator['’]?s Narrative[^:]*:\s*(.*)$", ln, re.I):
            draft["narrative"] = m.group(1).strip()
            note("narrative", draft["narrative"], ln)
        if m := re.search(r"Field Diagram[^:]*:\s*(.*)$", ln, re.I):
            draft["diagram"] = m.group(1).strip()
            note("diagram", draft["diagram"], ln)
    if date is not None:
        hh, mm = time or (0, 0)
        try:
            draft["crash_time"] = datetime(*date, hh, mm).isoformat()
            note("crash_time", draft["crash_time"], date_line)
        except ValueError:
            pass
    draft["units"] = [units[k] for k in sorted(units)]
    order = {u["unit"]: i for i, u in enumerate(draft["units"])}
    for f in fields:  # unit paths by position in the draft
        if f["path"].startswith("unit:"):
            n, _, rest = f["path"][5:].partition(".")
            f["path"] = f"units[{order[int(n)]}].{rest}"
    return draft, fields
