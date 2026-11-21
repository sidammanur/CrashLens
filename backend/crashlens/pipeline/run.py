"""Stage orchestration for background tasks: each function runs a chain of stages for one case and leaves
status.json at a resting stage (`awaiting_calibration`, `done` or `failed`)."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .. import db
from ..schemas import Calibration, CaseMeta, Detections, FramesManifest, ReconReport, Scene
from . import facts as facts_stage
from . import frames as frames_stage
from . import perception
from .reconstruct import ReconstructionError, reconstruct
from .status import write_json_atomic, write_status

log = logging.getLogger(__name__)

# Outputs that depend on the frames; cleared whenever frames are re-extracted.
DERIVED = ("detections.json", "calibration.json", "scene.json", "recon.json", "facts.json", "lights.json",
           "render.json", "render.mp4")


def clear_derived(case_dir: Path, keep_detections: bool = False) -> None:
    for name in DERIVED:
        if keep_detections and name in ("detections.json", "calibration.json"):
            continue
        (case_dir / name).unlink(missing_ok=True)


def extract_and_detect(case_dir: Path) -> None:
    if frames_stage.run_extract(case_dir):
        perception.run_detect(case_dir)


def reconstruct_and_judge(case_dir: Path) -> None:
    """Calibration saved -> reconstruction -> facts -> done. Disputes on an older analysis are voided."""
    try:
        meta = CaseMeta.model_validate_json((case_dir / "case.json").read_text())
        calib = Calibration.model_validate_json((case_dir / "calibration.json").read_text())
        manifest = FramesManifest.model_validate_json((case_dir / "frames.json").read_text())
        dets = Detections.model_validate_json((case_dir / "detections.json").read_text())
        write_status(case_dir, "reconstructing", 0, "Calibrating the road plane")

        def progress(pct: float, msg: str) -> None:
            write_status(case_dir, "reconstructing", pct, msg)

        rec = reconstruct(
            case_id=meta.case_id, sha=meta.evidence_sha256, location_type=meta.location_type, fps=manifest.fps,
            clip_start_s=manifest.clip_start_s, impact_t_clip=manifest.impact_t_clip,
            frame_paths=[case_dir / manifest.dir / f.file for f in manifest.frames], dets=dets,
            points=calib.points, width_m=calib.width_m, length_m=calib.length_m,
            tap=(calib.other.frame, calib.other.u, calib.other.v) if calib.other else None, progress=progress,
        )
        scene = Scene.model_validate(rec.scene)
        report = ReconReport.model_validate(rec.report)
        write_status(case_dir, "judging", 0, "Extracting facts and applying the rules")
        facts = facts_stage.extract(scene.model_dump(), meta, report.model_dump(), rec.light_states)
        write_json_atomic(case_dir / "scene.json", scene.model_dump())
        write_json_atomic(case_dir / "recon.json", report.model_dump())
        write_json_atomic(case_dir / "lights.json", {"evidence_sha256": meta.evidence_sha256, "fps": manifest.fps,
                                                     "states": rec.light_states})
        write_json_atomic(case_dir / "facts.json", [f.model_dump() for f in facts])
        db.void_disputes(meta.case_id)
        write_status(case_dir, "done", 100, f"{len(facts)} facts measured")
    except ReconstructionError as e:
        write_status(case_dir, "failed", 0, f"Reconstruction failed: {e}")
    except Exception as e:  # noqa: BLE001
        log.exception("reconstruction failed")
        write_status(case_dir, "failed", 0, f"Reconstruction failed: {e}")


def load_json(case_dir: Path, name: str) -> dict:
    return json.loads((case_dir / name).read_text())
