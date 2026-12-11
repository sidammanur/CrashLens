"""Synthetic evidence fixtures, generated in code: never a real document or photo.

Every image carries "SAMPLE: NOT A REAL PHOTO" and every report "SAMPLE: NOT A REAL REPORT". The CR-3-style form
uses invented names, numbers and places; it only mimics the field layout of the Texas CR-3 so text extraction and
pre-fill can be tested.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PHOTO_MARK = "SAMPLE: NOT A REAL PHOTO"
REPORT_MARK = "SAMPLE: NOT A REAL REPORT"


def sample_jpeg(taken_at: str | None = None, gps: bool = False, shade: int = 140, size=(320, 200)) -> bytes:
    """A grey JPEG with the SAMPLE mark; EXIF DateTimeOriginal ("YYYY:MM:DD HH:MM:SS") and a GPS block if asked."""
    img = Image.fromarray(np.full((size[1], size[0], 3), shade, np.uint8))
    ImageDraw.Draw(img).text((8, 8), PHOTO_MARK, fill=(255, 255, 255))
    exif = Image.Exif()
    if taken_at:
        exif.get_ifd(0x8769)[0x9003] = taken_at  # ExifIFD.DateTimeOriginal
    if gps:
        g = exif.get_ifd(0x8825)
        g[1], g[2], g[3], g[4] = "N", (30.0, 16.0, 0.0), "W", (97.0, 44.0, 0.0)  # an invented position
    out = io.BytesIO()
    img.save(out, "JPEG", exif=exif.tobytes() if (taken_at or gps) else b"")
    return out.getvalue()


def sample_png() -> bytes:
    img = Image.fromarray(np.full((120, 200, 3), 90, np.uint8))
    ImageDraw.Draw(img).text((8, 8), PHOTO_MARK, fill=(255, 255, 255))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def sample_heic(tmp: Path, taken_at: str | None = None) -> bytes:
    """A HEIC (via macOS ImageIO) of the SAMPLE JPEG. Darwin only."""
    if sys.platform != "darwin":
        raise RuntimeError("HEIC fixtures need macOS ImageIO")
    import Quartz
    from Foundation import NSURL

    src_path = tmp / "sample.png"
    src_path.write_bytes(sample_png())
    src = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(str(src_path)), None)
    img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
    out = tmp / "sample.heic"
    dst = Quartz.CGImageDestinationCreateWithURL(NSURL.fileURLWithPath_(str(out)), "public.heic", 1, None)
    props = (
        {Quartz.kCGImagePropertyExifDictionary: {Quartz.kCGImagePropertyExifDateTimeOriginal: taken_at}}
        if taken_at
        else None
    )
    Quartz.CGImageDestinationAddImage(dst, img, props)
    assert Quartz.CGImageDestinationFinalize(dst)
    return out.read_bytes()


def _pdf(lines: list[str]) -> bytes:
    """A one-page PDF with a real text layer (Helvetica), one line per entry."""

    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    body = "BT /F1 10 Tf 40 760 Td 13 TL " + " ".join(f"({esc(line)}) Tj T*" for line in lines) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> "
        ">>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def sample_cr3_pdf(
    unit1_factor: str = "37",
    unit2_factor: str = "",
    charge_unit: int | None = 1,
    charge: str = "FTYROW TURNING LEFT TRC 545.152",
) -> bytes:
    """A fake CR-3-style report: two units, contributing factors (code sheet item 38), a charge, conditions, and a
    narrative. All personal data is invented."""
    lines = [
        REPORT_MARK,
        "TEXAS PEACE OFFICER'S CRASH REPORT (SAMPLE LAYOUT)",
        "Crash Date: 11/20/2026   Crash Time: 0815",
        "Unit 1  Veh Year: 2019  Make: SAMPLEMAKE  Model: SEDAN  Color: BLU  LP Num: SAMPLE1",
        "Unit 1  Driver Name: DOE, JANE Q  DOB: 01/02/1980  Address: 1 SAMPLE ST, NOWHERE TX",
        "Unit 1  DL/ID Num: 00000001",
        "Unit 2  Veh Year: 2021  Make: SAMPLEMAKE  Model: PICKUP  Color: RED  LP Num: SAMPLE2",
        "Unit 2  Driver Name: ROE, RICHARD  DOB: 03/04/1975  Address: 2 SAMPLE AVE, NOWHERE TX",
        "Unit 2  DL/ID Num: 00000002",
        f"Contributing Factors Unit 1: {unit1_factor}",
        f"Contributing Factors Unit 2: {unit2_factor}",
        "Weather Cond: 1   Light Cond: 1   Surface Condition: 1",
    ]
    if charge_unit is not None:
        lines.append(f"Charges Unit {charge_unit}: {charge}  Citation/Reference Num: SAMPLE-0001")
    lines += [
        "Investigator's Narrative: UNIT 1 TURNED LEFT IN FRONT OF UNIT 2. (SAMPLE TEXT)",
        "Field Diagram: Unit 1 northbound turning west; Unit 2 southbound. (SAMPLE TEXT)",
        REPORT_MARK,
    ]
    return _pdf(lines)
