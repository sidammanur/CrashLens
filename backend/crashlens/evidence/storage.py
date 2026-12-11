"""Evidence items on disk: <case>/evidence/index.json + <case>/evidence/<id>/original.<ext> (+ display.jpg for HEIC).

Inside the case folder only (backend/data/ is gitignored), hashed with SHA-256 as the bytes arrive, stamped with the
time received, typed by content (never by file name). Nothing here leaves the machine."""

from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO

from ..pipeline.status import now_iso, write_json_atomic
from . import media

KINDS = ("police_report", "photo", "witness", "video", "other")
ALLOWED = {
    "police_report": {media.PDF, media.JPEG, media.PNG, media.HEIC},
    "photo": {media.JPEG, media.PNG, media.HEIC},
    "witness": {media.PDF, media.JPEG, media.PNG, media.HEIC},
    "video": {media.MP4, media.MOV},
    "other": {media.PDF, media.JPEG, media.PNG, media.HEIC},
}
MAX_FILE_BYTES = 25 * 1024 * 1024  # a document or photo
MAX_VIDEO_BYTES = 500 * 1024 * 1024  # a second video (same limit as the main upload)
MAX_CASE_BYTES = 1024 * 1024 * 1024  # all evidence of one case
MAX_TEXT_CHARS = 20000
EXIF_MISMATCH_H = 24.0
CHUNK = 1 << 20
STATUS_NOTE = {
    "video": "Stored and listed; not analysed (second-video analysis is future work).",
    "other": "Stored and listed only.",
}

_locks: dict[str, threading.Lock] = {}
_guard = threading.Lock()


class EvidenceRejected(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _lock(case_dir: Path) -> threading.Lock:
    with _guard:
        return _locks.setdefault(str(case_dir), threading.Lock())


def root(case_dir: Path) -> Path:
    return case_dir / "evidence"


def _writable(case_dir: Path) -> None:
    """Bundled sample cases live in the repository (backend/fixtures/) and are read-only: evidence is only ever
    written into a real case's folder under backend/data/ (gitignored)."""
    from .. import store

    if store.FIXTURES_DIR.resolve() in case_dir.resolve().parents:
        raise EvidenceRejected(409, "This is a bundled sample case (read-only): evidence can't be attached to it")


def _index(case_dir: Path) -> dict[str, Any]:
    p = root(case_dir) / "index.json"
    return json.loads(p.read_text()) if p.is_file() else {"crash_time": None, "items": []}


def _save(case_dir: Path, idx: dict[str, Any]) -> None:
    root(case_dir).mkdir(parents=True, exist_ok=True)
    write_json_atomic(root(case_dir) / "index.json", idx)


def crash_time(case_dir: Path) -> dict | None:
    """{"value": ISO local time, "source": "police_report" | "user"}: a confirmed police report's crash date/time wins
    over one the user typed. None if neither is known."""
    idx = _index(case_dir)
    for it in idx["items"]:
        ann = it.get("annotation") or {}
        if it["kind"] == "police_report" and ann.get("crash_time"):
            return {"value": ann["crash_time"], "source": "police_report"}
    return idx.get("crash_time")


def set_crash_time(case_dir: Path, value: str | None) -> None:
    _writable(case_dir)
    if value is not None:
        datetime.fromisoformat(value)  # ValueError on a malformed time
    with _lock(case_dir):
        idx = _index(case_dir)
        idx["crash_time"] = None if value is None else {"value": value, "source": "user"}
        _save(case_dir, idx)


def time_check(item: dict, crash: dict | None) -> dict | None:
    """The photo's EXIF time next to the crash time; a mismatch is more than 24 h apart."""
    if item.get("exif") is None:
        return None
    taken = item["exif"].get("taken_at")
    if not taken:
        return {"status": "no_exif_time"}
    if crash is None:
        return {"status": "no_crash_time"}
    hours = round((datetime.fromisoformat(taken) - datetime.fromisoformat(crash["value"])).total_seconds() / 3600, 1)
    return {
        "status": "mismatch" if abs(hours) > EXIF_MISMATCH_H else "ok",
        "hours_from_crash": hours,
        "crash_time_source": crash["source"],
    }


def items(case_dir: Path) -> dict[str, Any]:
    idx = _index(case_dir)
    crash = crash_time(case_dir)
    return {"crash_time": crash, "items": [{**it, "time_check": time_check(it, crash)} for it in idx["items"]]}


def get(case_dir: Path, item_id: str) -> dict:
    it = next((i for i in _index(case_dir)["items"] if i["id"] == item_id), None)
    if it is None:
        raise EvidenceRejected(404, f"No evidence item {item_id}")
    return it


def file_path(case_dir: Path, item: dict, preview: bool = False) -> Path | None:
    d = root(case_dir) / item["id"]
    if preview and item.get("preview") == "display.jpg":
        return d / "display.jpg"
    if item.get("mime"):
        return d / f"original{media.EXT[item['mime']]}"
    return None


def _used_bytes(idx: dict) -> int:
    return sum(int(i.get("size") or 0) for i in idx["items"])


def add(
    case_dir: Path,
    kind: str,
    filename: str | None,
    src: BinaryIO | None,
    note: str | None = None,
    text: str | None = None,
) -> dict:
    """Store one item. A witness statement may be typed text without a file; every other kind needs a file."""
    _writable(case_dir)
    if kind not in KINDS:
        raise EvidenceRejected(422, f"kind must be one of {', '.join(KINDS)}")
    if src is None and not (kind == "witness" and text):
        raise EvidenceRejected(422, "A file is required (a witness statement can be typed instead)")
    if text is not None and len(text) > MAX_TEXT_CHARS:
        raise EvidenceRejected(413, f"Text is longer than {MAX_TEXT_CHARS} characters")
    limit = MAX_VIDEO_BYTES if kind == "video" else MAX_FILE_BYTES
    item_id = "E" + secrets.token_hex(4)
    d = root(case_dir) / item_id
    with _lock(case_dir):
        idx = _index(case_dir)
        d.mkdir(parents=True, exist_ok=False)
        try:
            item: dict[str, Any] = {
                "id": item_id,
                "kind": kind,
                "filename": filename,
                "note": note or None,
                "text": text or None,
                "mime": None,
                "size": 0,
                "preview": None,
                "exif": None,
                "annotation": None,
                "status_note": STATUS_NOTE.get(kind),
            }
            if src is not None:
                tmp = d / "upload.part"
                h, total, head = hashlib.sha256(), 0, b""
                item["received_at"] = now_iso()
                with tmp.open("wb") as out:
                    while chunk := src.read(CHUNK):
                        if len(head) < 16:
                            head = (head + chunk)[:16]
                        total += len(chunk)
                        if total > limit:
                            raise EvidenceRejected(
                                413, f"File exceeds the {limit // (1024 * 1024)} MB limit for {kind}"
                            )
                        h.update(chunk)
                        out.write(chunk)
                if total == 0:
                    raise EvidenceRejected(400, "The file is empty")
                mime = media.sniff(head)
                if mime is None or mime not in ALLOWED[kind]:
                    names = sorted(media.EXT[m].lstrip(".").upper() for m in ALLOWED[kind])
                    raise EvidenceRejected(
                        415, f"Not an accepted file for {kind.replace('_', ' ')}: the content isn't {', '.join(names)}"
                    )
                if _used_bytes(idx) + total > MAX_CASE_BYTES:
                    raise EvidenceRejected(
                        413, f"The case's evidence would exceed {MAX_CASE_BYTES // (1024 * 1024)} MB"
                    )
                sha = h.hexdigest()
                tmp.rename(d / f"original{media.EXT[mime]}")
                item.update(mime=mime, size=total, sha256=sha)
                if mime == media.HEIC:
                    try:
                        media.heic_to_jpeg(d / "original.heic", d / "display.jpg")
                        item["preview"] = "display.jpg"
                    except (RuntimeError, ValueError) as e:
                        item["status_note"] = f"Stored; no preview ({e})."
                elif mime in (media.JPEG, media.PNG):
                    item["preview"] = "original"
                if mime in (media.JPEG, media.PNG, media.HEIC):
                    item["exif"] = media.read_exif(d / f"original{media.EXT[mime]}", mime)
            else:
                item["received_at"] = now_iso()
                item["sha256"] = hashlib.sha256(text.encode()).hexdigest()  # typed statement: hash of its text
            dup = next((i for i in idx["items"] if i.get("sha256") == item["sha256"]), None)
            if dup is not None:
                raise EvidenceRejected(409, f"Duplicate: the same content is already attached as {dup['id']}")
            idx["items"].append(item)
            _save(case_dir, idx)
            return item
        except BaseException:
            shutil.rmtree(d, ignore_errors=True)
            raise


def delete(case_dir: Path, item_id: str) -> None:
    _writable(case_dir)
    with _lock(case_dir):
        idx = _index(case_dir)
        if not any(i["id"] == item_id for i in idx["items"]):
            raise EvidenceRejected(404, f"No evidence item {item_id}")
        idx["items"] = [i for i in idx["items"] if i["id"] != item_id]
        _save(case_dir, idx)
        shutil.rmtree(root(case_dir) / item_id, ignore_errors=True)


def set_annotation(case_dir: Path, item_id: str, annotation: dict | None) -> dict:
    _writable(case_dir)
    with _lock(case_dir):
        idx = _index(case_dir)
        it = next((i for i in idx["items"] if i["id"] == item_id), None)
        if it is None:
            raise EvidenceRejected(404, f"No evidence item {item_id}")
        it["annotation"] = annotation
        it["annotated_at"] = now_iso() if annotation is not None else None
        _save(case_dir, idx)
        return it
