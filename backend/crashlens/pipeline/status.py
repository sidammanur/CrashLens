"""status.json: pipeline progress for a case. Written atomically (temp file + rename)."""

from __future__ import annotations

import json
import os
import platform
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..schemas import Stage, Status


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json_atomic(path: Path, data: Any) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_status(case_dir: Path, stage: Stage, percent: float, message: str) -> Status:
    st = Status(stage=stage, percent=round(max(0.0, min(100.0, percent)), 1), message=message, updated_at=now_iso())
    write_json_atomic(case_dir / "status.json", st.model_dump())
    return st


STALE_AFTER_S = 120
INTERRUPTED = "Processing was interrupted (the server may have restarted). Try again."


def read_status(case_dir: Path) -> Status | None:
    """Current status. A running stage that hasn't been touched for 120 s is reported as failed
    (the worker died with the server); the file itself is left alone."""
    p = case_dir / "status.json"
    if not p.is_file():
        return None
    st = Status.model_validate_json(p.read_text())
    if st.stage in ("queued", "analyzing", "extracting", "detecting", "tracking", "reconstructing", "judging"):
        try:
            age = (
                datetime.now(timezone.utc)
                - datetime.strptime(st.updated_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            ).total_seconds()
        except ValueError:
            return st
        if age > STALE_AFTER_S:
            return Status(stage="failed", percent=0, message=INTERRUPTED, updated_at=st.updated_at)
    return st


@contextmanager
def timed(case_dir: Path, stage: str):
    """Wall-clock time of one pipeline stage, merged into timings.json (the performance baseline)."""
    t0 = time.perf_counter()
    try:
        yield
    finally:
        path = case_dir / "timings.json"
        try:
            data = json.loads(path.read_text()) if path.is_file() else {}
        except (OSError, ValueError):
            data = {}
        data.setdefault("stages", {})[stage] = round(time.perf_counter() - t0, 4)
        data["machine"] = {
            "platform": platform.platform(),
            "processor": platform.processor() or platform.machine(),
            "python": platform.python_version(),
        }
        write_json_atomic(path, data)
