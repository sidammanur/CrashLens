"""Ingest stage runner: probe -> jolt scan + scrub thumbnails -> impact estimate. Writes video.json, impact.json."""

from __future__ import annotations

import shutil
from pathlib import Path

from ..schemas import CropInfo, ImpactCandidate, ImpactInfo, ImpactSignal, ImpactSignals, VideoInfo
from . import impact as imp
from . import video
from .status import timed, write_json_atomic, write_status


LONG_VIDEO_S = 45.0  # longer than this: crop an excerpt around the crash


def find_original(case_dir: Path) -> Path:
    for ext in (".mp4", ".mov"):
        p = case_dir / f"original{ext}"
        if p.is_file():
            return p
    raise FileNotFoundError("The uploaded video is missing from this case. Upload it again.")


def run_ingest(case_dir: Path, evidence_sha256: str) -> None:
    """Analyze an uploaded clip. Ends in `awaiting_impact`, or `failed` with a message."""
    with timed(case_dir, "ingest"):
        _run_ingest(case_dir, evidence_sha256)


def _run_ingest(case_dir: Path, evidence_sha256: str) -> None:
    try:
        write_status(case_dir, "analyzing", 0, "Reading video")
        src = find_original(case_dir)
        pr = video.probe(src)
        thumbs_dir = case_dir / "thumbs"
        shutil.rmtree(thumbs_dir, ignore_errors=True)
        long_video = pr.duration_s > LONG_VIDEO_S
        msg = (
            f"Scanning {pr.duration_s / 60:.1f} min of footage for the crash"
            if long_video
            else "Scanning frames for the impact"
        )
        write_status(case_dir, "analyzing", 2, msg)
        tfps = video.thumb_rate(pr.duration_s)
        sc = video.scan(
            src,
            pr.fps,
            thumbs_dir,
            total_hint=pr.frame_count,
            thumb_fps=tfps,
            on_progress=lambda f: write_status(case_dir, "analyzing", 2 + 83 * f, msg),
        )
        if sc.frames_read < 2:
            raise video.VideoError("The video has fewer than 2 frames. Upload a longer clip.")
        duration = sc.frames_read / pr.fps

        write_status(case_dir, "analyzing", 92, "Finding the moment of impact")
        v_t, v_z = imp.peak_time(sc.jolt_values, sc.jolt_times, imp.VISUAL_Z_THRESHOLD)
        audio = imp.audio_onset(src)
        a_t, a_z = audio if audio is not None else (None, None)
        auto_t = imp.combine(v_t, a_t)
        cands = [
            ImpactCandidate(t=round(t, 3), score=round(z, 2))
            for t, z in imp.candidates(sc.jolt_values, sc.jolt_times, imp.VISUAL_Z_THRESHOLD)
        ]
        if (
            auto_t is not None
            and cands
            and abs(cands[0].t - auto_t) > 1e-6
            and not any(abs(c.t - auto_t) < 1 for c in cands)
        ):
            cands.insert(0, ImpactCandidate(t=round(auto_t, 3), score=round(v_z or 0.0, 2)))

        # Long footage: cut a short excerpt around the most likely crash so nobody scrubs through minutes of driving.
        crop = None
        if long_video and auto_t is not None:
            write_status(case_dir, "analyzing", 88, "Cropping the footage around the crash")
            start, end = video.crop_window(auto_t, duration)
            video.write_crop(src, pr.fps, start, end, case_dir / "crop.mp4")
            crop = CropInfo(start_s=round(start, 3), end_s=round(end, 3), around_t=round(auto_t, 3))

        info = VideoInfo(
            evidence_sha256=evidence_sha256,
            fps=pr.fps,
            frame_count=sc.frames_read,
            duration_s=round(duration, 4),
            width=pr.width,
            height=pr.height,
            thumb_fps=round(tfps, 4),
            thumbs=sc.thumbs,
        )
        impact = ImpactInfo(
            evidence_sha256=evidence_sha256,
            auto_t=None if auto_t is None else round(auto_t, 3),
            signals=ImpactSignals(
                visual=ImpactSignal(
                    t=None if v_t is None else round(v_t, 3), score=v_z, threshold=imp.VISUAL_Z_THRESHOLD
                ),
                audio=None
                if audio is None
                else ImpactSignal(t=None if a_t is None else round(a_t, 3), score=a_z, threshold=imp.AUDIO_Z_THRESHOLD),
            ),
            candidates=cands,
            crop=crop,
        )
        write_json_atomic(case_dir / "video.json", info.model_dump())
        write_json_atomic(case_dir / "impact.json", impact.model_dump())
        write_status(case_dir, "analyzing", 96, "Checking the video layout")
        from . import layout

        write_json_atomic(case_dir / "layout.json", layout.detect(src, evidence_sha256))
        write_status(case_dir, "awaiting_impact", 100, "Confirm the moment of impact")
    except Exception as e:  # noqa: BLE001 - surface any failure to the user via status
        write_status(case_dir, "failed", 0, f"Analysis failed: {e}")
