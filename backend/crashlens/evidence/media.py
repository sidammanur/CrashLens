"""File types by content, HEIC -> JPEG for display, EXIF time / GPS, and metadata-free copies for export.

All on this machine: Pillow for JPEG/PNG, macOS ImageIO (pyobjc Quartz) for HEIC."""

from __future__ import annotations

import io
import sys
from datetime import datetime
from pathlib import Path

from PIL import Image

PDF, JPEG, PNG, HEIC, MP4, MOV = (
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/heic",
    "video/mp4",
    "video/quicktime",
)
EXT = {PDF: ".pdf", JPEG: ".jpg", PNG: ".png", HEIC: ".heic", MP4: ".mp4", MOV: ".mov"}
_HEIC_BRANDS = {b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"mif1", b"msf1"}
_MP4_BRANDS = {b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"M4V ", b"dash", b"iso4", b"iso5", b"iso6"}


def sniff(head: bytes) -> str | None:
    """MIME type from the first bytes of a file (not its name), or None for anything not accepted."""
    if head.startswith(b"%PDF-"):
        return PDF
    if head.startswith(b"\xff\xd8\xff"):
        return JPEG
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return PNG
    if len(head) >= 12 and head[4:8] == b"ftyp":
        brand = head[8:12]
        if brand in _HEIC_BRANDS:
            return HEIC
        if brand == b"qt  ":
            return MOV
        if brand in _MP4_BRANDS:
            return MP4
    return None


def heic_to_jpeg(src: Path, dst: Path) -> None:
    """Convert a HEIC to a JPEG for display (the original is kept). macOS ImageIO."""
    if sys.platform != "darwin":
        raise RuntimeError("HEIC conversion needs macOS ImageIO on this machine")
    import Quartz
    from Foundation import NSURL

    s = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(str(src)), None)
    img = Quartz.CGImageSourceCreateImageAtIndex(s, 0, None) if s else None
    if img is None:
        raise ValueError("not a readable HEIC image")
    d = Quartz.CGImageDestinationCreateWithURL(NSURL.fileURLWithPath_(str(dst)), "public.jpeg", 1, None)
    Quartz.CGImageDestinationAddImage(d, img, {Quartz.kCGImageDestinationLossyCompressionQuality: 0.9})
    if not Quartz.CGImageDestinationFinalize(d):
        raise ValueError("HEIC to JPEG conversion failed")


def _iso(exif_time: str | None) -> str | None:
    if not exif_time:
        return None
    try:
        return datetime.strptime(str(exif_time).strip("\x00 "), "%Y:%m:%d %H:%M:%S").isoformat()
    except ValueError:
        return None


def read_exif(path: Path, mime: str) -> dict:
    """{"taken_at": ISO local time or None, "gps": bool, "fields": number of EXIF fields}. Images only."""
    if mime in (JPEG, PNG):
        with Image.open(path) as im:
            ex = im.getexif()
            sub = ex.get_ifd(0x8769)
            taken = sub.get(0x9003) or sub.get(0x9004) or ex.get(0x0132)
            gps = bool(ex.get_ifd(0x8825))
            return {"taken_at": _iso(taken), "gps": gps, "fields": len(ex) + len(sub)}
    if mime == HEIC and sys.platform == "darwin":
        import Quartz
        from Foundation import NSURL

        s = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(str(path)), None)
        p = dict(Quartz.CGImageSourceCopyPropertiesAtIndex(s, 0, None) or {}) if s else {}
        ex = dict(p.get(Quartz.kCGImagePropertyExifDictionary) or {})
        return {
            "taken_at": _iso(ex.get(Quartz.kCGImagePropertyExifDateTimeOriginal)),
            "gps": bool(p.get(Quartz.kCGImagePropertyGPSDictionary)),
            "fields": len(ex),
        }
    return {"taken_at": None, "gps": False, "fields": 0}


def stripped_jpeg(path: Path) -> bytes:
    """A copy with no metadata at all (no EXIF, no GPS): the pixels re-encoded as JPEG. For export."""
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        clean = Image.new("RGB", rgb.size)
        clean.paste(rgb)
        out = io.BytesIO()
        clean.save(out, "JPEG", quality=90)
        return out.getvalue()
