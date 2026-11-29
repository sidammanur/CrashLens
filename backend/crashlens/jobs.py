"""One heavy job at a time, first come first served (docs/edge-cases.md M-03).

Ingest, frame extraction + detection and reconstruction each use the whole machine (video decoding, YOLO on the GPU,
own-motion tracking) and YOLO / MPS are not safe to drive from several threads at once. FastAPI runs background tasks
concurrently, so every heavy stage goes through `run`, which takes a ticket and waits its turn. While waiting, the
case's status is "queued" with its position, refreshed every HEARTBEAT_S so that a server restart (which loses the
in-memory queue) shows up as a stale status and the case can be retried.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path

from .pipeline.status import write_status

HEARTBEAT_S = 30.0

_cond = threading.Condition()
_next_ticket = 0
_serving = 0


def on_queued(case_dir: Path, ahead: int) -> None:
    write_status(case_dir, "queued", 0, f"Waiting for {ahead} earlier case{'s' if ahead != 1 else ''} to finish")


def run(fn: Callable[..., object], case_dir: Path, *args: object) -> None:
    """Run fn(case_dir, *args) when every job queued before it has finished."""
    global _next_ticket, _serving
    with _cond:
        ticket = _next_ticket
        _next_ticket += 1
        ahead = ticket - _serving
        if ahead > 0:
            on_queued(case_dir, ahead)
        while _serving != ticket:
            if not _cond.wait(timeout=HEARTBEAT_S):
                on_queued(case_dir, ticket - _serving)  # heartbeat with the current position
    try:
        fn(case_dir, *args)
    finally:
        with _cond:
            _serving += 1
            _cond.notify_all()
