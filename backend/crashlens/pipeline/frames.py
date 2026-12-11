"""Frame extraction stage: [impact-5 s, impact+2 s] resampled to 10 fps (spec 1.4)."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from .. import perf
from ..schemas import FrameEntry, FramesManifest, ImpactInfo, VideoInfo
from . import video
from .ingest import find_original
from .status import write_json_atomic, write_status


# (a) decoded frames of the most recent extraction, keyed by its frames directory (CRASHLENS_FRAMES=memory).
_MEMORY: dict[str, list] = {}


def cached_frames(frames_dir: Path) -> list | None:
    return _MEMORY.get(str(frames_dir))


class _Sink(list):
    """(g) A frame list that also hands each frame to a bounded queue as it's decoded (blocks when the queue is
    full, so a slow consumer slows the producer instead of piling frames up)."""

    def __init__(self, q):
        super().__init__()
        self.q = q

    def append(self, frame) -> None:
        super().append(frame)
        self.q.put(frame)


def run_extract(case_dir: Path, sink=None, final_status: bool = True) -> bool:
    """Extract frames around the confirmed impact. Ends in `awaiting_calibration` (True), or `failed` (False).
    sink: a queue that receives each decoded frame as soon as it exists (pipelined mode; implies memory frames).
    final_status=False leaves the status to the concurrent detection stage."""
    try:
        vinfo = VideoInfo.model_validate(json.loads((case_dir / "video.json").read_text()))
        impact = ImpactInfo.model_validate(json.loads((case_dir / "impact.json").read_text()))
        if impact.confirmed_t is None:
            raise ValueError("Confirm the moment of impact first.")
        write_status(case_dir, "extracting", 0, "Preparing the frames around the crash")
        start, _end, src_times = video.window_times(impact.confirmed_t, vinfo.duration_s)
        # Frames go into a fresh versioned dir; the manifest that points at it is written last
        # (atomically), so the served manifest never references missing files.
        dirname = f"frames-{uuid.uuid4().hex[:8]}"
        out = case_dir / dirname
        keep: list | None = _Sink(sink) if sink is not None else ([] if perf.memory_frames() else None)
        video.extract(
            find_original(case_dir),
            vinfo.fps,
            vinfo.frame_count,
            src_times,
            out,
            on_progress=lambda f: write_status(
                case_dir, "extracting", 100 * f, "Preparing the frames around the crash"
            ),
            keep=keep,
            crop=None
            if impact.road_view is None
            else (impact.road_view.x, impact.road_view.y, impact.road_view.w, impact.road_view.h),
        )
        manifest = FramesManifest(
            evidence_sha256=vinfo.evidence_sha256,
            fps=video.OUT_FPS,
            clip_start_s=round(start, 4),
            impact_t_clip=round(impact.confirmed_t - start, 4),
            source_fps=vinfo.fps,
            dir=dirname,
            frames=[
                FrameEntry(i=k, t=round(k / video.OUT_FPS, 4), src_t=ts, file=f"{k:03d}.jpg")
                for k, ts in enumerate(src_times)
            ],
        )
        write_json_atomic(case_dir / "frames.json", manifest.model_dump())
        if keep is not None:
            _MEMORY.clear()  # one case at a time: ~2.7 MB per 1280x720 frame
            _MEMORY[str(out)] = keep
        for old in case_dir.glob("frames-*"):
            if old.name != dirname:
                shutil.rmtree(old, ignore_errors=True)
        if final_status:
            write_status(case_dir, "awaiting_calibration", 100, f"{len(src_times)} frames ready")
        return True
    except Exception as e:  # noqa: BLE001
        write_status(
            case_dir,
            "failed",
            0,
            f"Couldn't prepare the frames around the crash: {e} Try another impact time, or upload the video again.",
        )
        return False
