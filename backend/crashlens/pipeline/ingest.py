"""Ingest stage runner: probe -> jolt scan + scrub thumbnails -> impact estimate. Writes video.json, impact.json."""

from __future__ import annotations

import shutil
from pathlib import Path

from ..schemas import ImpactInfo, ImpactSignal, ImpactSignals, VideoInfo
from . import impact as imp
from . import video
from .status import write_json_atomic, write_status


def find_original(case_dir: Path) -> Path:
    for ext in (".mp4", ".mov"):
        p = case_dir / f"original{ext}"
        if p.is_file():
            return p
    raise FileNotFoundError("original video missing")


def run_ingest(case_dir: Path, evidence_sha256: str) -> None:
    """Analyze an uploaded clip. Ends in `awaiting_impact`, or `failed` with a message."""
    try:
        write_status(case_dir, "analyzing", 0, "Reading video")
        src = find_original(case_dir)
        pr = video.probe(src)
        thumbs_dir = case_dir / "thumbs"
        shutil.rmtree(thumbs_dir, ignore_errors=True)
        write_status(case_dir, "analyzing", 2, "Scanning frames for the impact")
        sc = video.scan(
            src, pr.fps, thumbs_dir, total_hint=pr.frame_count,
            on_progress=lambda f: write_status(case_dir, "analyzing", 2 + 88 * f, "Scanning frames for the impact"),
        )
        if sc.frames_read < 2:
            raise video.VideoError("video has fewer than 2 frames")
        duration = sc.frames_read / pr.fps

        write_status(case_dir, "analyzing", 92, "Estimating impact time")
        v_t, v_z = imp.peak_time(sc.jolt_values, sc.jolt_times, imp.VISUAL_Z_THRESHOLD)
        audio = imp.audio_onset(src)
        a_t, a_z = audio if audio is not None else (None, None)
        auto_t = imp.combine(v_t, a_t)

        info = VideoInfo(
            evidence_sha256=evidence_sha256, fps=pr.fps, frame_count=sc.frames_read,
            duration_s=round(duration, 4), width=pr.width, height=pr.height,
            thumb_fps=video.THUMB_FPS, thumbs=sc.thumbs,
        )
        impact = ImpactInfo(
            evidence_sha256=evidence_sha256,
            auto_t=None if auto_t is None else round(auto_t, 3),
            signals=ImpactSignals(
                visual=ImpactSignal(t=None if v_t is None else round(v_t, 3), score=v_z, threshold=imp.VISUAL_Z_THRESHOLD),
                audio=None if audio is None else ImpactSignal(
                    t=None if a_t is None else round(a_t, 3), score=a_z, threshold=imp.AUDIO_Z_THRESHOLD),
            ),
        )
        write_json_atomic(case_dir / "video.json", info.model_dump())
        write_json_atomic(case_dir / "impact.json", impact.model_dump())
        write_status(case_dir, "awaiting_impact", 100, "Confirm the moment of impact")
    except Exception as e:  # noqa: BLE001 - surface any failure to the user via status
        write_status(case_dir, "failed", 0, f"Analysis failed: {e}")
