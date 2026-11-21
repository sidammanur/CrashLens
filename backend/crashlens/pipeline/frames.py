"""Frame extraction stage: [impact-5 s, impact+2 s] resampled to 10 fps (spec 1.4)."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from ..schemas import FrameEntry, FramesManifest, ImpactInfo, VideoInfo
from . import video
from .ingest import find_original
from .status import write_json_atomic, write_status


def run_extract(case_dir: Path) -> bool:
    """Extract frames around the confirmed impact. Ends in `awaiting_calibration` (True), or `failed` (False)."""
    try:
        vinfo = VideoInfo.model_validate(json.loads((case_dir / "video.json").read_text()))
        impact = ImpactInfo.model_validate(json.loads((case_dir / "impact.json").read_text()))
        if impact.confirmed_t is None:
            raise ValueError("impact not confirmed")
        write_status(case_dir, "extracting", 0, "Extracting frames at 10 fps")
        start, _end, src_times = video.window_times(impact.confirmed_t, vinfo.duration_s)
        # Frames go into a fresh versioned dir; the manifest that points at it is written last
        # (atomically), so the served manifest never references missing files.
        dirname = f"frames-{uuid.uuid4().hex[:8]}"
        out = case_dir / dirname
        video.extract(
            find_original(case_dir), vinfo.fps, vinfo.frame_count, src_times, out,
            on_progress=lambda f: write_status(case_dir, "extracting", 100 * f, "Extracting frames at 10 fps"),
        )
        manifest = FramesManifest(
            evidence_sha256=vinfo.evidence_sha256, fps=video.OUT_FPS, clip_start_s=round(start, 4),
            impact_t_clip=round(impact.confirmed_t - start, 4), source_fps=vinfo.fps, dir=dirname,
            frames=[
                FrameEntry(i=k, t=round(k / video.OUT_FPS, 4), src_t=ts, file=f"{k:03d}.jpg")
                for k, ts in enumerate(src_times)
            ],
        )
        write_json_atomic(case_dir / "frames.json", manifest.model_dump())
        for old in case_dir.glob("frames-*"):
            if old.name != dirname:
                shutil.rmtree(old, ignore_errors=True)
        write_status(case_dir, "awaiting_calibration", 100, f"{len(src_times)} frames ready")
        return True
    except Exception as e:  # noqa: BLE001
        write_status(case_dir, "failed", 0, f"Frame extraction failed: {e}")
        return False
