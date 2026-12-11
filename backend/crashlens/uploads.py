"""Upload handling: stream to disk while hashing (hash first, spec 1.2), then validate."""

from __future__ import annotations

import hashlib
import secrets
import shutil
from pathlib import Path
from typing import BinaryIO

from . import store
from .pipeline import video
from .pipeline.status import now_iso

MAX_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB: a long dashcam recording
MAX_DURATION_S = 30 * 60.0  # long footage is fine: the crash is found and the clip cropped around it
ALLOWED_EXT = (".mp4", ".mov")
CHUNK = 1024 * 1024


class UploadRejected(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def extension(filename: str | None) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise UploadRejected(415, "Only .mp4 and .mov files are accepted")
    return ext


def new_case_dir() -> tuple[str, Path]:
    case_id = secrets.token_hex(6)
    d = store.DATA_DIR / "cases" / case_id
    d.mkdir(parents=True, exist_ok=False)
    return case_id, d


def stream_to_disk(src: BinaryIO, dest: Path) -> tuple[str, str]:
    """Copy in chunks, SHA-256 over the raw bytes as they pass. Returns (sha256, received_at)."""
    h = hashlib.sha256()
    received_at = now_iso()
    total = 0
    with dest.open("wb") as out:
        while chunk := src.read(CHUNK):
            total += len(chunk)
            if total > MAX_BYTES:
                raise UploadRejected(413, f"File exceeds the {MAX_BYTES // (1024 * 1024)} MB limit")
            h.update(chunk)
            out.write(chunk)
    if total == 0:
        raise UploadRejected(400, "The uploaded file is empty")
    return h.hexdigest(), received_at


def validate_video(path: Path) -> video.Probe:
    try:
        pr = video.probe(path)
    except video.VideoError as e:
        raise UploadRejected(400, f"Not a readable video: {e}") from None
    if pr.duration_s > MAX_DURATION_S:
        raise UploadRejected(
            422, f"Video is {pr.duration_s / 60:.0f} min long; the limit is {MAX_DURATION_S / 60:.0f} min."
        )
    return pr


def discard(case_dir: Path) -> None:
    shutil.rmtree(case_dir, ignore_errors=True)
