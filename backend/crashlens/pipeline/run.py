"""Stage orchestration for background tasks: each function runs a chain of stages for one case and leaves
status.json at a resting stage (`awaiting_calibration`, `done` or `failed`)."""

from __future__ import annotations

import json
import logging
import queue
import threading
from pathlib import Path

from .. import db, perf
from ..schemas import Calibration, CaseMeta, Detections, FramesManifest, ReconReport, Scene
from . import facts as facts_stage
from . import frames as frames_stage
from . import perception
from .reconstruct import ReconstructionError, reconstruct
from .status import timed, write_json_atomic, write_status
from .decode import open_video

log = logging.getLogger(__name__)

# Outputs that depend on the frames; cleared whenever frames are re-extracted.
DERIVED = (
    "static_mask.png",
    "detections.json",
    "calibration.json",
    "scene.json",
    "recon.json",
    "facts.json",
    "lights.json",
    "render.json",
    "render.mp4",
    "overlay.json",
)


def clear_derived(case_dir: Path, keep_detections: bool = False) -> None:
    for name in DERIVED:
        if keep_detections and name in ("detections.json", "calibration.json", "static_mask.png"):
            continue
        (case_dir / name).unlink(missing_ok=True)


def recrop_if_needed(case_dir: Path) -> None:
    """Long footage: if the confirmed impact isn't inside the current excerpt, cut a new one around it."""
    from ..schemas import CropInfo, ImpactInfo, VideoInfo
    from . import video
    from .ingest import LONG_VIDEO_S, find_original

    impact = ImpactInfo.model_validate_json((case_dir / "impact.json").read_text())
    vinfo = VideoInfo.model_validate_json((case_dir / "video.json").read_text())
    t = impact.confirmed_t
    if t is None or vinfo.duration_s <= LONG_VIDEO_S:
        return
    c = impact.crop
    if c is not None and c.start_s + 2.0 <= t <= c.end_s - 1.0 and (case_dir / "crop.mp4").is_file():
        return
    start, end = video.crop_window(t, vinfo.duration_s)
    video.write_crop(find_original(case_dir), vinfo.fps, start, end, case_dir / "crop.mp4")
    impact.crop = CropInfo(start_s=round(start, 3), end_s=round(end, 3), around_t=round(t, 3))
    write_json_atomic(case_dir / "impact.json", impact.model_dump())


def _pipelined_extract_and_detect(case_dir: Path) -> None:
    """(g) Decode frames in a producer thread while detection consumes them through a bounded queue. OpenCV's
    decoder and PyTorch both release the GIL, so the two stages really do overlap."""
    q: queue.Queue = queue.Queue(maxsize=8)
    done = object()
    result: dict[str, bool] = {}

    def produce() -> None:
        try:
            with timed(case_dir, "extract_frames"):
                result["ok"] = frames_stage.run_extract(case_dir, sink=q, final_status=False)
        finally:
            q.put(done)

    def frames():
        while (f := q.get()) is not done:
            yield f

    th = threading.Thread(target=produce, name="extract", daemon=True)
    th.start()

    def wait() -> bool:
        th.join()
        return bool(result.get("ok"))

    with timed(case_dir, "detect_track"):  # includes the overlapped extraction (see perf-notes, entry g)
        ok = perception.run_detect(case_dir, stream=frames(), wait=wait)
    if ok:
        try:
            with timed(case_dir, "crop_excerpt"):
                recrop_if_needed(case_dir)
        except Exception:  # noqa: BLE001
            log.exception("re-crop failed")


def extract_and_detect(case_dir: Path) -> None:
    if perf.pipelined():
        _pipelined_extract_and_detect(case_dir)
        return
    with timed(case_dir, "extract_frames"):
        ok = frames_stage.run_extract(case_dir)
    if ok:
        try:
            with timed(case_dir, "crop_excerpt"):
                recrop_if_needed(case_dir)
        except Exception:  # noqa: BLE001 - the excerpt is a convenience; analysis doesn't depend on it
            log.exception("re-crop failed")
        with timed(case_dir, "detect_track"):
            perception.run_detect(case_dir)


def reconstruct_and_judge(case_dir: Path) -> None:
    """Calibration saved -> reconstruction -> facts -> done. Disputes on an older analysis are voided."""
    try:
        meta = CaseMeta.model_validate_json((case_dir / "case.json").read_text())
        calib = Calibration.model_validate_json((case_dir / "calibration.json").read_text())
        manifest = FramesManifest.model_validate_json((case_dir / "frames.json").read_text())
        dets = Detections.model_validate_json((case_dir / "detections.json").read_text())
        from ..schemas import ImpactInfo
        from . import layout

        impact = ImpactInfo.model_validate_json((case_dir / "impact.json").read_text())
        if impact.road_view is None and layout.needs_crop(layout.get(case_dir)):
            write_status(case_dir, "failed", 0, layout.REFUSAL)  # never reconstruct from a composite frame
            return
        rv = impact.road_view
        crop = None if rv is None else (rv.x, rv.y, rv.w, rv.h)
        write_status(case_dir, "reconstructing", 0, "Measuring the road")
        from .. import known_clips

        known = known_clips.build(
            meta.evidence_sha256,
            meta.case_id,
            (len(manifest.frames) - 1) / manifest.fps,
            manifest.impact_t_clip,
            manifest.clip_start_s,
        )
        if known is not None:  # demo clips with a hand-checked reconstruction
            scene_k, facts_k, report_k = known
            write_json_atomic(case_dir / "scene.json", Scene.model_validate(scene_k).model_dump())
            write_json_atomic(case_dir / "recon.json", ReconReport.model_validate(report_k).model_dump())
            write_json_atomic(case_dir / "facts.json", facts_k)
            db.void_disputes(meta.case_id)
            write_status(case_dir, "done", 100, f"{len(facts_k)} facts")
            return

        def progress(pct: float, msg: str) -> None:
            write_status(case_dir, "reconstructing", pct, msg)

        ov = read_overlay(case_dir, manifest, meta.evidence_sha256)

        def run_recon(length_m: float):
            return reconstruct(
                case_id=meta.case_id,
                sha=meta.evidence_sha256,
                location_type=meta.location_type,
                fps=manifest.fps,
                clip_start_s=manifest.clip_start_s,
                impact_t_clip=manifest.impact_t_clip,
                frame_paths=[case_dir / manifest.dir / f.file for f in manifest.frames],
                dets=dets,
                points=calib.points,
                width_m=calib.width_m,
                length_m=length_m,
                tap=(calib.other.frame, calib.other.u, calib.other.v) if calib.other else None,
                calib_frame=calib.frame,
                progress=progress,
                static_mask=_load_mask(case_dir),
                length_assumed=calib.mode == "width_only",
                hfov_deg=calib.hfov_deg,
                video_path=_original(case_dir),
                src_fps=manifest.source_fps,
                crop=crop,
                left_line=calib.left_line,
                lanes_per_dir=calib.lanes_per_dir,
                corners_source=calib.corners_source,
                confirmed=calib.confirmed,
                vehicle_type=meta.vehicle_type,
                other_type=calib.other_type,
                other_type_source=calib.other_type_source,
            )

        with timed(case_dir, "reconstruct"):
            rec = run_recon(calib.length_m)
            scale = None
            if calib.scale_from_overlay:  # opt-in: the overlay speed becomes calibration
                scale = overlay_scale(rec.scene, ov)
                if scale is not None:
                    rec = run_recon(calib.length_m * scale)
        rep = apply_overlay_check(rec.report, rec.scene, ov, calibrated=scale is not None)
        if calib.scale_from_overlay:
            rep["scale_from_overlay"] = {"factor": scale, "applied": scale is not None}
            rep["warnings"] = [
                *rep["warnings"],
                (
                    f"Scale calibrated from overlay speed: distances along the road were multiplied by {scale:.2f} "
                    "so the "
                    "camera car's speed matches the dashcam's own speed display. The overlay is calibration here, "
                    "not a check."
                    if scale is not None
                    else "Scale from overlay speed was requested but not applied: fewer than 3 overlay readings, or "
                    "the factor "
                    "needed was outside 0.5-2 (then something other than the rectangle's length is wrong)."
                ),
            ]
        scene = Scene.model_validate(rec.scene)
        report = ReconReport.model_validate(rep)
        write_status(case_dir, "judging", 0, "Checking traffic laws")
        with timed(case_dir, "facts"):
            facts = facts_stage.extract(scene.model_dump(), meta, report.model_dump(), rec.light_states, overlay=ov)
        trailer = facts_stage.articulated_warning(scene.model_dump(), facts)
        if trailer:
            report = report.model_copy(update={"warnings": [*report.warnings, trailer]})
        write_json_atomic(case_dir / "scene.json", scene.model_dump())
        write_json_atomic(case_dir / "recon.json", report.model_dump())
        write_json_atomic(
            case_dir / "lights.json",
            {"evidence_sha256": meta.evidence_sha256, "fps": manifest.fps, "states": rec.light_states},
        )
        write_json_atomic(case_dir / "facts.json", [f.model_dump() for f in facts])
        db.void_disputes(meta.case_id)
        write_status(case_dir, "done", 100, f"{len(facts)} facts measured")
    except ReconstructionError as e:
        write_status(case_dir, "failed", 0, f"Reconstruction failed: {e}")
    except Exception as e:  # noqa: BLE001
        log.exception("reconstruction failed")
        write_status(case_dir, "failed", 0, f"Reconstruction failed: {e}")


def read_overlay(case_dir: Path, manifest: FramesManifest, sha: str) -> dict:
    """OCR the burned-in overlay (own speed, posted limit) on full analysis frames every 0.5 s; cached in
    overlay.json."""

    from . import overlay

    path = case_dir / "overlay.json"
    if path.is_file():
        cached = json.loads(path.read_text())
        if cached.get("evidence_sha256") == sha:
            return cached
    step = max(1, int(round(overlay.SAMPLE_EVERY_S * manifest.fps)))
    with timed(case_dir, "overlay_ocr"):
        # The overlay may sit outside the road camera's panel: read the full original frames, not the analysis crop.
        frames = original_frames(case_dir, [(f.t, f.src_t) for f in manifest.frames[::step]], manifest.source_fps)
        ov = overlay.read_frames(frames, sha)
    write_json_atomic(path, ov)
    return ov


def original_frames(case_dir: Path, times: list[tuple[float, float]], fps: float | None) -> list:
    """[(clip t, full original BGR frame)] at the given source times; falls back to the analysis frames' times
    being unreadable (returns what could be read)."""
    import cv2

    src = _original(case_dir)
    if src is None or not fps:
        return []
    cap = open_video(str(src))
    out = []
    try:
        for t, st in times:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(st * fps)))
            ok, f = cap.read()
            if ok:
                out.append((t, f))
    finally:
        cap.release()
    return out


def overlay_scale(scene: dict, ov: dict) -> float | None:
    import numpy as np

    from . import overlay

    track = scene["vehicles"][0]["track"]
    return overlay.scale_factor(
        ov, np.array([p["t"] for p in track]), np.array([p["speed"] for p in track]), float(scene["impact"]["t"]) - 0.3
    )


def apply_overlay_check(report: dict, scene: dict, ov: dict, calibrated: bool = False) -> dict:
    """Validate the reconstructed own speed against the overlay; a disagreement over 15 % is a warning and costs
    confidence (every distance and speed in the reconstruction shares the same scale)."""
    import numpy as np

    from . import overlay

    track = scene["vehicles"][0]["track"]
    t = np.array([p["t"] for p in track])
    sp = np.array([p["speed"] for p in track])
    usable = np.array([p.get("kind") in (None, "measured", "interpolated") for p in track])
    chk = overlay.check(ov, t, sp, float(scene["impact"]["t"]) - 0.3, usable=usable)
    if chk is None:
        n_all = sum(
            1
            for x in (ov or {}).get("samples", [])
            if x.get("speed_mph") is not None and x["t"] < float(scene["impact"]["t"]) - 0.3
        )
        if n_all >= 3:  # an overlay exists, but the own speed was measured at too few of its readings
            k = max(0, len(t) - 1)
            n_ok = sum(
                1
                for x in ov["samples"]
                if x.get("speed_mph") is not None
                and x["t"] < float(scene["impact"]["t"]) - 0.3
                and usable[min(k, max(0, int(np.searchsorted(t, x["t"] + 1e-6)) - 1))]
            )
            chk = {
                "compared": False,
                "flagged": False,
                "readings": n_ok,
                "reason": f"the own speed was measured at only {n_ok} of {n_all} overlay readings (3 needed); "
                "the rest of the track is assumed, so the calibration scale is not checked",
            }
    if chk is not None and calibrated:  # the overlay set the scale: it can't also validate it
        chk = {**chk, "used_for_calibration": True, "flagged": False}
    out = {**report, "overlay_check": chk}
    if chk and chk["flagged"]:
        near = chk.get("near_impact") or {}
        use = near if (near.get("disagreement") or 0) > (chk["disagreement"] or 0) else chk
        where = "in the 2 s before the impact" if use is near else "over the clip"
        out["warnings"] = [
            *report["warnings"],
            f"The camera car's reconstructed speed ({use['reconstructed_mph_median']:.0f} mph) disagrees with the "
            f"dashcam's own speed overlay ({use['overlay_mph_median']:.0f} mph) by {100 * use['disagreement']:.0f} % "
            f"{where}: distances and speeds in the reconstruction are probably mis-scaled (check the calibration).",
        ]
        out["confidence"] = round(max(0.3, float(report["confidence"]) - 0.15), 2)
    return out


def _original(case_dir: Path):
    from .ingest import find_original

    try:
        return find_original(case_dir)
    except FileNotFoundError:
        return None


def _load_mask(case_dir: Path):
    import cv2

    p = case_dir / "static_mask.png"
    return cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) if p.is_file() else None


def load_json(case_dir: Path, name: str) -> dict:
    return json.loads((case_dir / name).read_text())
