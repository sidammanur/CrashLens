"""FastAPI app. Run: backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --reload"""

from __future__ import annotations

import json
import math
import threading
from pathlib import Path
from typing import Any, Literal

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

from . import jobs, lens, render, store, uploads, vehicles, verdicts
from .disputes import DisputeInvalid
from .evidence import storage as ev_storage
from .pipeline import ingest
from .pipeline import run as pipeline_run
from .pipeline.reconstruct import ReconstructionError, homography, length_from_lens
from .pipeline.status import now_iso, read_status, write_json_atomic, write_status
from .schemas import (
    Calibration,
    CalibrationRequest,
    CaseMeta,
    Detections,
    DisputeRequest,
    DisputeResponse,
    FramesManifest,
    ImpactConfirm,
    ImpactInfo,
    LanesRequest,
    LocationRequest,
    ReconReport,
    Scene,
    Status,
    VehicleTypesRequest,
    UploadResponse,
    Verdict,
    VideoInfo,
    VideoInfoWithImpact,
)

app = FastAPI(title="CrashLens API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _cap_upload_size(request: Request, call_next):  # type: ignore[no-untyped-def]
    """Reject an oversized upload from its Content-Length before the body is parsed/spooled."""
    if request.method == "POST" and request.url.path == "/cases":
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > uploads.MAX_BYTES + 1024 * 1024:
            limit = uploads.MAX_BYTES // (1024 * 1024)
            return JSONResponse({"detail": f"File exceeds the {limit} MB limit"}, status_code=413)
    return await call_next(request)


def _not_found(case_id: str) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail=f"There is no case {case_id} on this machine. Pick it from the list of earlier cases, or upload the "
        "video again.",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/vehicle-types")
def vehicle_types() -> list[dict]:
    """Every vehicle type (crashlens/vehicle_types.yaml): the upload form's and the tap screen's dropdowns."""
    return vehicles.public()


@app.get("/cases", response_model=list[CaseMeta])
def list_cases() -> list[CaseMeta]:
    return store.list_cases()


@app.get("/cases/{case_id}", response_model=CaseMeta)
def get_case(case_id: str) -> CaseMeta:
    try:
        return store.load_case(case_id)
    except store.CaseNotFound:
        raise _not_found(case_id) from None


@app.get("/cases/{case_id}/scene", response_model=Scene)
def get_scene(case_id: str) -> Scene:
    try:
        return store.load_scene(case_id)
    except store.CaseNotFound:
        raise _not_found(case_id) from None


@app.get("/cases/{case_id}/verdict", response_model=Verdict)
def get_verdict(case_id: str) -> Verdict:
    try:
        return verdicts.get_verdict(case_id)
    except store.CaseNotFound:
        raise _not_found(case_id) from None


@app.post("/cases/{case_id}/disputes", response_model=DisputeResponse)
def post_dispute(case_id: str, body: DisputeRequest) -> DisputeResponse:
    try:
        record, verdict = verdicts.submit(case_id, body)
    except store.CaseNotFound:
        raise _not_found(case_id) from None
    except verdicts.FactNotFound:
        raise HTTPException(status_code=404, detail=f"fact not found: {body.fact_id}") from None
    except DisputeInvalid as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    except verdicts.TooManyDisputes:
        raise HTTPException(status_code=409, detail="too many active disputes; reset first") from None
    return DisputeResponse(dispute=record, verdict=verdict)


@app.delete("/cases/{case_id}/disputes", response_model=Verdict)
def reset_disputes(case_id: str) -> Verdict:
    """Demo reset: voids (never deletes) every dispute for the case."""
    try:
        return verdicts.reset(case_id)
    except store.CaseNotFound:
        raise _not_found(case_id) from None


# ---------------------------------------------------------------- real video (Slice R1)
_locks_guard = threading.Lock()
_locks: dict[str, threading.Lock] = {}


def _case_lock(case_id: str) -> threading.Lock:
    """Per-case lock serializing stage transitions (check + move to the next stage)."""
    with _locks_guard:
        return _locks.setdefault(case_id, threading.Lock())


def _dir(case_id: str) -> Path:
    try:
        return store.case_dir(case_id)
    except store.CaseNotFound:
        raise _not_found(case_id) from None


def _json_file(case_dir: Path, name: str, what: str) -> Any:
    p = case_dir / name
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"{what} not available yet")
    return json.loads(p.read_text())


def resolve_hfov(hfov_deg: float | None, camera_type: str | None, width: int, height: int) -> float:
    """The lens angle for a calibration: the one the user picked, else the camera type's prior for this frame."""
    return float(hfov_deg) if hfov_deg is not None else lens.hfov_for(camera_type, width, height)


@app.post("/cases", status_code=201, response_model=UploadResponse)
def upload_case(
    background: BackgroundTasks,
    video: UploadFile = File(...),
    location_type: Literal["intersection_signal", "intersection_stop", "multilane_road", "parking_lot"] = Form(...),
    user_vehicle: Literal["A", "B"] = Form("A"),
    description: str = Form("", max_length=2000),
    posted_limit_mph: float | None = Form(None, ge=5, le=85),
    weather: str | None = Form(None, max_length=40),
    surface: Literal["dry", "wet"] | None = Form(None),
    vehicle_type: str = Form("compact_sedan"),
    camera_facing: Literal["front", "rear"] = Form("front"),
    camera_type: Literal["dashcam", "phone", "other"] = Form("dashcam"),
    camera_car_involved: Literal["yes", "no"] = Form("yes"),
) -> UploadResponse:
    if vehicle_type not in vehicles.ALL_IDS:
        raise HTTPException(
            status_code=422, detail=f"Unknown vehicle type {vehicle_type!r}; one of {', '.join(vehicles.TYPES)}"
        )
    # Not supported yet (docs/edge-cases.md C-02, C-05): refused before anything is stored.
    if camera_facing == "rear":
        raise HTTPException(
            status_code=422,
            detail=(
                "Rear-facing camera footage isn't supported yet: the reconstruction assumes a camera looking forward "
                "over "
                "the hood of the car it is mounted in."
            ),
        )
    if camera_car_involved == "no":
        raise HTTPException(
            status_code=422,
            detail=(
                "Footage from a camera car that wasn't in the crash (witness footage) isn't supported yet: the "
                "analysis "
                "treats the camera car as one of the two drivers."
            ),
        )
    try:
        ext = uploads.extension(video.filename)
        case_id, case_dir = uploads.new_case_dir()
    except uploads.UploadRejected as e:
        raise HTTPException(status_code=e.status, detail=e.message) from None
    try:
        sha, received_at = uploads.stream_to_disk(video.file, case_dir / f"original{ext}")
        uploads.validate_video(case_dir / f"original{ext}")
        meta = CaseMeta(
            case_id=case_id,
            evidence_sha256=sha,
            received_at=received_at,
            location_type=location_type,
            user_vehicle=user_vehicle,
            description=description,
            posted_limit_mph=posted_limit_mph,
            weather=weather or None,
            surface=surface,
            sample=False,
            camera_type=camera_type,
            vehicle_type=vehicle_type,
        )
        write_json_atomic(case_dir / "case.json", meta.model_dump())
        write_status(case_dir, "uploaded", 100, "Upload received")
    except uploads.UploadRejected as e:
        uploads.discard(case_dir)
        raise HTTPException(status_code=e.status, detail=e.message) from None
    except BaseException:
        uploads.discard(case_dir)
        raise
    background.add_task(jobs.run, ingest.run_ingest, case_dir, sha)
    return UploadResponse(case_id=case_id, evidence_sha256=sha, received_at=received_at)


@app.get("/cases/{case_id}/status", response_model=Status)
def get_status(case_id: str) -> Status:
    st = read_status(_dir(case_id))
    if st is None:
        raise HTTPException(
            status_code=404, detail="This case has no progress to show yet. Upload the video again if it never started."
        )
    return st


_MEDIA = {".mp4": "video/mp4", ".mov": "video/quicktime"}


@app.get("/cases/{case_id}/video")
def get_video(case_id: str) -> FileResponse:
    """The original upload. FileResponse serves HTTP Range requests (206) so <video> can seek."""
    d = _dir(case_id)
    try:
        p = ingest.find_original(d)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="no video for this case") from None
    return FileResponse(p, media_type=_MEDIA[p.suffix])


@app.get("/cases/{case_id}/crop.mp4")
def get_crop(case_id: str) -> FileResponse:
    """The automatic excerpt around the crash for long footage (H.264; times in impact.json `crop`)."""
    p = _dir(case_id) / "crop.mp4"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="no cropped excerpt for this case (the video is short)")
    return FileResponse(p, media_type="video/mp4")


@app.get("/cases/{case_id}/video-info", response_model=VideoInfoWithImpact)
def get_video_info(case_id: str) -> VideoInfoWithImpact:
    d = _dir(case_id)
    info = VideoInfo.model_validate(_json_file(d, "video.json", "video analysis"))
    impact = ImpactInfo.model_validate(_json_file(d, "impact.json", "impact estimate"))
    return VideoInfoWithImpact(**info.model_dump(), impact=impact)


@app.get("/cases/{case_id}/frames-info", response_model=FramesManifest)
def get_frames_info(case_id: str) -> FramesManifest:
    return FramesManifest.model_validate(_json_file(_dir(case_id), "frames.json", "extracted frames"))


def _jpeg(case_dir: Path, folder: str, names: list[str], n: int) -> FileResponse:
    # The filename comes from our own manifest, indexed by an int; no user string touches the path.
    if n < 0 or n >= len(names):
        raise HTTPException(status_code=404, detail=f"{folder} index out of range: {n}")
    p = case_dir / folder / names[n]
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"{folder} file missing")
    return FileResponse(p, media_type="image/jpeg")


@app.get("/cases/{case_id}/thumbs/{n}")
def get_thumb(case_id: str, n: int) -> FileResponse:
    d = _dir(case_id)
    info = VideoInfo.model_validate(_json_file(d, "video.json", "video analysis"))
    return _jpeg(d, "thumbs", info.thumbs, n)


@app.get("/cases/{case_id}/frames/{n}")
def get_frame(case_id: str, n: int) -> FileResponse:
    d = _dir(case_id)
    manifest = FramesManifest.model_validate(_json_file(d, "frames.json", "extracted frames"))
    return _jpeg(d, manifest.dir, [f.file for f in manifest.frames], n)


@app.post("/cases/{case_id}/impact", response_model=Status)
def confirm_impact(case_id: str, body: ImpactConfirm, background: BackgroundTasks) -> Status:
    d = _dir(case_id)
    with _case_lock(case_id):  # check + transition to `extracting` is one atomic step
        st = read_status(d)
        if (
            st is None
            or st.stage not in ("awaiting_impact", "awaiting_calibration", "done", "failed")
            or not (d / "impact.json").is_file()
        ):
            raise HTTPException(status_code=409, detail="This case is not ready for an impact time right now")
        info = VideoInfo.model_validate(_json_file(d, "video.json", "video analysis"))
        if not math.isfinite(body.t) or not 0 <= body.t <= info.duration_s:
            raise HTTPException(
                status_code=422,
                detail=f"The impact time must be between 0 and {info.duration_s:.2f} s. Scrub to the moment of contact "
                "and set it again.",
            )
        from .pipeline import layout

        rv = body.road_view
        if rv is not None and (rv.x + rv.w > info.width or rv.y + rv.h > info.height):
            raise HTTPException(status_code=422, detail="The road-camera crop must lie inside the frame")
        if rv is None and layout.needs_crop(layout.get(d)):
            raise HTTPException(status_code=422, detail=layout.REFUSAL)
        impact = ImpactInfo.model_validate(_json_file(d, "impact.json", "impact estimate"))
        impact.confirmed_t = round(body.t, 3)
        impact.road_view = rv
        write_json_atomic(d / "impact.json", impact.model_dump())
        pipeline_run.clear_derived(d)  # new frames invalidate detections, calibration and results
        new = write_status(
            d, "extracting", 0, "Preparing the frames around the crash"
        )  # visible before the task starts
    background.add_task(jobs.run, pipeline_run.extract_and_detect, d)
    return new


@app.post("/cases/{case_id}/reingest", response_model=Status)
def reingest(case_id: str, background: BackgroundTasks) -> Status:
    """Retry analysis of an interrupted or failed ingest. Only allowed from `failed`."""
    d = _dir(case_id)
    with _case_lock(case_id):
        st = read_status(d)
        if st is None or st.stage != "failed":
            raise HTTPException(status_code=409, detail="Only a failed case can be re-analyzed")
        meta = store.load_case(case_id)
        new = write_status(d, "analyzing", 0, "Reading video")
    background.add_task(jobs.run, ingest.run_ingest, d, meta.evidence_sha256)
    return new


@app.get("/cases/{case_id}/layout")
def get_layout(case_id: str) -> dict:
    """One camera view, letterboxed, or an edited / broadcast composite (with a suggested road-camera crop)."""
    from .pipeline import layout

    return layout.get(_dir(case_id))


# ---------------------------------------------------------------- perception + reconstruction (Slices R2-R4)
@app.get("/cases/{case_id}/candidates")
def get_candidates(case_id: str) -> dict:
    """Which detected vehicle is plausibly the other party, ranked (closing, nearness at impact, convergence on
    A's path). The user must tap one unless exactly one is plausible."""
    from .pipeline.reconstruct import merge_fragments, rank_candidates

    d = _dir(case_id)
    dets = merge_fragments(Detections.model_validate(_json_file(d, "detections.json", "detections")))
    fr = FramesManifest.model_validate(_json_file(d, "frames.json", "frames"))
    imp = min(len(dets.frames) - 1, int(round(fr.impact_t_clip * fr.fps)))
    ranked = rank_candidates(dets, imp)
    plausible = [c["track"] for c in ranked if c["plausible"]]
    return {"impact_frame": imp, "candidates": ranked, "plausible": plausible, "tap_required": len(plausible) != 1}


@app.get("/cases/{case_id}/other-type")
def get_other_type(case_id: str, frame: int, u: float, v: float) -> dict:
    """B's suggested vehicle type for a tap on the tap screen: the tapped vehicle (the same pick reconstruction
    makes), its detector class over the track and its boxes' height/width. A suggestion only: the user confirms or
    overrides it, and reconstruction refines an unconfirmed one with B's measured height."""
    from collections import Counter

    from .pipeline.reconstruct import merge_fragments, other_boxes, pick_other_track, other_size_evidence

    d = _dir(case_id)
    dets = merge_fragments(Detections.model_validate(_json_file(d, "detections.json", "detections")))
    fr = FramesManifest.model_validate(_json_file(d, "frames.json", "frames"))
    imp = min(len(dets.frames) - 1, int(round(fr.impact_t_clip * fr.fps)))
    if not (0 <= frame < len(dets.frames)):
        raise HTTPException(status_code=422, detail="The tap must be on a frame of the clip")
    track = pick_other_track(dets, (frame, u, v), imp)
    boxes = other_boxes(dets, track)
    if not boxes:
        raise HTTPException(status_code=404, detail="No tracked vehicle at that tap")
    cls = Counter(o.cls for o in boxes.values()).most_common(1)[0][0]
    _, aspect, n = other_size_evidence(boxes, None, imp + 1, dets.width, dets.height)
    tid, why = vehicles.suggest(cls, aspect=aspect)
    return {
        "track": track,
        "type": tid,
        "why": why,
        "cls": cls,
        "aspect": None if aspect is None else round(aspect, 2),
        "boxes": n,
    }


@app.get("/cases/{case_id}/detections", response_model=Detections)
def get_detections(case_id: str) -> Detections:
    return Detections.model_validate(_json_file(_dir(case_id), "detections.json", "detections"))


@app.get("/cases/{case_id}/calibration", response_model=Calibration | None)
def get_calibration(case_id: str) -> Calibration | None:
    """The case's calibration, or null while there is none yet (an unknown case is still a 404)."""
    d = _dir(case_id)
    if not (d / "calibration.json").is_file():
        return None
    return Calibration.model_validate(_json_file(d, "calibration.json", "calibration"))


@app.get("/cases/{case_id}/recon", response_model=ReconReport | None)
def get_recon(case_id: str) -> ReconReport | None:
    """The reconstruction report, or null when the case has none (results-only samples, or not reconstructed yet)."""
    d = _dir(case_id)
    if not (d / "recon.json").is_file():
        return None
    return ReconReport.model_validate(_json_file(d, "recon.json", "reconstruction report"))


@app.post("/cases/{case_id}/calibration/check")
def check_calibration(case_id: str, body: CalibrationRequest) -> dict:
    """Live feedback while placing the corners: which corners will snap onto lane paint (and why not), and shape
    problems with the rectangle. Nothing is saved."""
    import cv2

    from .pipeline.reconstruct import corner_report, quad_problems

    d = _dir(case_id)
    fr = FramesManifest.model_validate(_json_file(d, "frames.json", "frames"))
    k = min(max(0, body.frame), len(fr.frames) - 1)
    img = cv2.imread(str(d / fr.dir / fr.frames[k].file), cv2.IMREAD_COLOR)  # colour: yellow paint
    if img is None:
        raise HTTPException(status_code=404, detail="Frame not found")
    from .pipeline.lanecount import suggest as suggest_lanes

    return {
        "corners": corner_report(img, body.points),
        "problems": quad_problems(body.points),
        "lanes": suggest_lanes(img, body.points, body.left_line),  # a suggestion: the user confirms the count
    }


@app.post("/cases/{case_id}/calibration", response_model=Status)
def post_calibration(case_id: str, body: CalibrationRequest, background: BackgroundTasks) -> Status:
    """Save the 4-point road rectangle (+ the tap on the other vehicle) and run reconstruction -> facts."""
    d = _dir(case_id)
    with _case_lock(case_id):
        st = read_status(d)
        if (
            st is None
            or st.stage not in ("awaiting_calibration", "done", "failed")
            or not (d / "detections.json").is_file()
        ):
            raise HTTPException(status_code=409, detail="This case is not ready for calibration right now")
        dets = Detections.model_validate(_json_file(d, "detections.json", "detections"))
        for u, v in body.points:
            if not (math.isfinite(u) and math.isfinite(v) and 0 <= u <= dets.width and 0 <= v <= dets.height):
                raise HTTPException(status_code=422, detail="Calibration points must lie inside the frame")
        if body.other is not None:
            if body.other.frame >= len(dets.frames) or not (
                0 <= body.other.u <= dets.width and 0 <= body.other.v <= dets.height
            ):
                raise HTTPException(
                    status_code=422, detail="The tap on the other vehicle must be inside a frame of the clip"
                )
        from .pipeline import layout

        impact = ImpactInfo.model_validate(_json_file(d, "impact.json", "impact estimate"))
        if impact.road_view is None and layout.needs_crop(layout.get(d)):
            raise HTTPException(status_code=422, detail=layout.REFUSAL)
        if body.other is None and dets.tracks:  # auto-select only when exactly one vehicle is plausibly the other party
            from .pipeline.reconstruct import merge_fragments, rank_candidates

            fr = FramesManifest.model_validate(_json_file(d, "frames.json", "frames"))
            imp = min(len(dets.frames) - 1, int(round(fr.impact_t_clip * fr.fps)))
            plausible = [c["track"] for c in rank_candidates(merge_fragments(dets), imp) if c["plausible"]]
            if len(plausible) != 1:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "Tap the other vehicle: "
                        + (
                            f"more than one could be the other car ({', '.join(f'#{t}' for t in plausible)})."
                            if plausible
                            else "none is clearly approaching yours before the impact."
                        )
                    ),
                )
        meta = store.load_case(case_id)
        body = body.model_copy(
            update={"hfov_deg": resolve_hfov(body.hfov_deg, meta.camera_type, dets.width, dets.height)}
        )
        try:
            if body.mode == "width_only":
                body = body.model_copy(
                    update={
                        "length_m": round(
                            length_from_lens(body.points, body.width_m, dets.width, dets.height, body.hfov_deg), 3
                        )
                    }
                )
            H = homography(body.points, body.width_m, body.length_m)
        except ReconstructionError as e:
            raise HTTPException(status_code=422, detail=str(e)) from None
        meta = store.load_case(case_id)
        calib = Calibration(
            **body.model_dump(),
            evidence_sha256=meta.evidence_sha256,
            homography=H.round(9).tolist(),
            created_at=now_iso(),
        )
        pipeline_run.clear_derived(d, keep_detections=True)
        (d / "type_change.json").unlink(missing_ok=True)  # a new analysis: an earlier before/after no longer applies
        write_json_atomic(d / "calibration.json", calib.model_dump())
        new = write_status(d, "reconstructing", 0, "Measuring the road")
    background.add_task(jobs.run, pipeline_run.reconstruct_and_judge, d)
    return new


def _verdict_summary(case_id: str) -> dict | None:
    try:
        v = verdicts.get_verdict(case_id)
    except Exception:  # noqa: BLE001 - no facts (failed analysis): nothing to compare
        return None
    return {
        "status": v.status,
        "split": None if v.split is None else v.split.model_dump(),
        "split_range": None if v.split_range is None else v.split_range.model_dump(),
        "confidence_level": v.confidence_level,
        "fired": [f"{r.rule_id}:{r.charges}" for r in v.fired_rules],
    }


@app.post("/cases/{case_id}/vehicle-types", response_model=Status)
def post_vehicle_types(case_id: str, body: VehicleTypesRequest, background: BackgroundTasks) -> Status:
    """Change A's and/or B's vehicle type and re-run only what depends on it: reconstruction, facts, verdict. The
    detections, the calibration clicks and the tap are reused (no re-detection). The verdict before is kept for
    GET /type-change."""
    d = _dir(case_id)
    with _case_lock(case_id):
        st = read_status(d)
        if st is None or st.stage not in ("done", "failed") or not (d / "calibration.json").is_file():
            raise HTTPException(status_code=409, detail="Vehicle types can be changed once the case has been analysed")
        meta = store.load_case(case_id)
        calib = Calibration.model_validate(_json_file(d, "calibration.json", "calibration"))
        recon = d / "recon.json"
        b_old = (json.loads(recon.read_text()).get("other_type") or {}).get("id") if recon.is_file() else None
        b_old = b_old or calib.other_type
        a_old = vehicles.normalize(meta.vehicle_type)
        a_new = vehicles.normalize(body.vehicle_type) if body.vehicle_type else a_old
        b_new = vehicles.normalize(body.other_type) if body.other_type else b_old
        before = _verdict_summary(case_id) if st.stage == "done" else None
        write_json_atomic(d / "case.json", meta.model_copy(update={"vehicle_type": a_new}).model_dump())
        if body.other_type:
            calib = calib.model_copy(update={"other_type": b_new, "other_type_source": "user"})
            write_json_atomic(d / "calibration.json", calib.model_dump())
        write_json_atomic(
            d / "type_change.json",
            {"at": now_iso(), "changed": {"A": [a_old, a_new], "B": [b_old, b_new]}, "before": before},
        )
        pipeline_run.clear_derived(d, keep_detections=True)
        new = write_status(d, "reconstructing", 0, "Re-running the reconstruction with the new vehicle types")
    background.add_task(jobs.run, pipeline_run.reconstruct_and_judge, d)
    return new




@app.post("/cases/{case_id}/location", response_model=Status)
def post_location(case_id: str, body: LocationRequest, background: BackgroundTasks) -> Status:
    """Correct the case's location type (it sets the road template and which rules can apply) and re-run only what
    depends on it: reconstruction, facts, verdict. The detections, the calibration and the tap are reused (no
    re-detection). Recorded in corrections.json with the verdict before, like a dispute."""
    d = _dir(case_id)
    with _case_lock(case_id):
        st = read_status(d)
        if st is None or st.stage not in ("done", "failed") or not (d / "calibration.json").is_file():
            raise HTTPException(status_code=409, detail="The location can be corrected once the case has been analysed")
        meta = store.load_case(case_id)
        if body.location_type == meta.location_type:
            raise HTTPException(status_code=400, detail="That is already the case's location type")
        log = _corrections(d)
        log.append({
            "kind": "location_type", "old": meta.location_type, "new": body.location_type, "at": now_iso(),
            "before": _verdict_summary(case_id) if st.stage == "done" else None,
        })
        write_json_atomic(d / "corrections.json", log)
        write_json_atomic(d / "case.json", meta.model_copy(update={"location_type": body.location_type}).model_dump())
        pipeline_run.clear_derived(d, keep_detections=True)
        new = write_status(d, "reconstructing", 0, "Re-running the reconstruction for the corrected location")
    background.add_task(jobs.run, pipeline_run.reconstruct_and_judge, d)
    return new


from .evidence.export import LOCATION_LABEL  # noqa: E402 - one wording for the app and the report


@app.get("/local-samples")
def get_local_samples() -> dict:
    """Real-footage samples for the viewer, from the gitignored local config (none in a public build)."""
    from .samples import local_samples

    return local_samples()


@app.post("/cases/{case_id}/lanes", response_model=Status)
def post_lanes(case_id: str, body: LanesRequest, background: BackgroundTasks) -> Status:
    """Correct the lanes per direction (it sets the road's width and where its centre line is) and re-run only what
    depends on it: reconstruction, facts, verdict, from the saved detections and calibration. Recorded in
    corrections.json with the verdict before, like the location type."""
    from .pipeline.reconstruct import default_lanes

    d = _dir(case_id)
    with _case_lock(case_id):
        st = read_status(d)
        if st is None or st.stage not in ("done", "failed") or not (d / "calibration.json").is_file():
            raise HTTPException(status_code=409, detail="The lanes can be corrected once the case has been analysed")
        meta = store.load_case(case_id)
        calib = Calibration.model_validate(_json_file(d, "calibration.json", "calibration"))
        old = calib.lanes_per_dir or default_lanes(meta.location_type)
        if body.lanes_per_dir == old:
            raise HTTPException(status_code=400, detail="That is already the road's number of lanes")
        log = _corrections(d)
        log.append({
            "kind": "lanes_per_dir", "old": old, "new": body.lanes_per_dir, "at": now_iso(),
            "before": _verdict_summary(case_id) if st.stage == "done" else None,
        })
        write_json_atomic(d / "corrections.json", log)
        calib = calib.model_copy(update={"lanes_per_dir": body.lanes_per_dir})
        write_json_atomic(d / "calibration.json", calib.model_dump())
        pipeline_run.clear_derived(d, keep_detections=True)
        new = write_status(d, "reconstructing", 0, "Re-running the reconstruction for the corrected lanes")
    background.add_task(jobs.run, pipeline_run.reconstruct_and_judge, d)
    return new


def _correction_label(c: dict) -> str:
    if c.get("kind") == "lanes_per_dir":
        return f"Lanes each way: {c['old']} → {c['new']}"
    old, new = (LOCATION_LABEL.get(c[k], c[k]) for k in ("old", "new"))
    return f"Location type: {old} → {new}"


def _corrections(d: Path) -> list[dict]:
    f = d / "corrections.json"
    return json.loads(f.read_text()) if f.is_file() else []


@app.get("/cases/{case_id}/corrections")
def get_corrections(case_id: str) -> dict:
    """Every user correction to the case (oldest first), each with the verdict before it and after it: the next
    correction's "before", or for the last one the verdict now (once the re-run has finished)."""
    d = _dir(case_id)
    log = _corrections(d)
    st = read_status(d)
    stage = st.stage if st else None
    now = _verdict_summary(case_id) if stage == "done" else None
    for k, c in enumerate(log):
        c["after"] = log[k + 1].get("before") if k + 1 < len(log) else now
        c["label"] = _correction_label(c)
    return {"corrections": log, "stage": stage}


@app.get("/cases/{case_id}/type-change")
def get_type_change(case_id: str) -> dict:
    """The last vehicle-type change: what changed, the verdict before, and the verdict now (once re-run)."""
    d = _dir(case_id)
    f = d / "type_change.json"
    if not f.is_file():
        return {"changed": False}  # no change made: a normal answer, not an error
    tc = json.loads(f.read_text())
    st = read_status(d)
    stage = st.stage if st else None
    return {**tc, "stage": stage, "after": _verdict_summary(case_id) if stage == "done" else None}


# ---------------------------------------------------------------- external evidence (stays on this machine)
def _ev_error(e: "ev_storage.EvidenceRejected") -> HTTPException:
    return HTTPException(status_code=e.status, detail=e.message)


@app.post("/cases/{case_id}/evidence", status_code=201)
def post_evidence(
    case_id: str,
    kind: str = Form(...),
    note: str | None = Form(None, max_length=1000),
    text: str | None = Form(None),
    file: UploadFile | None = File(None),
) -> dict:
    """Attach one evidence item: a police report, photo, witness statement (a file or typed text), second video or
    other document. Typed by content, SHA-256 on the bytes as they arrive, stored in the case folder only."""
    d = _dir(case_id)
    try:
        return ev_storage.add(d, kind, file.filename if file else None, file.file if file else None, note, text)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None


@app.get("/cases/{case_id}/evidence")
def list_evidence(case_id: str) -> dict:
    return ev_storage.items(_dir(case_id))


def _ev_file(case_id: str, item_id: str, preview: bool) -> FileResponse:
    d = _dir(case_id)
    try:
        it = ev_storage.get(d, item_id)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None
    p = ev_storage.file_path(d, it, preview=preview)
    if p is None or not p.is_file() or (preview and not it.get("preview")):
        raise HTTPException(status_code=404, detail="No file" + (" preview" if preview else "") + " for this item")
    mime = "image/jpeg" if preview and it.get("preview") == "display.jpg" else it["mime"]
    return FileResponse(p, media_type=mime, headers={"Cache-Control": "no-store"})


@app.get("/cases/{case_id}/evidence/{item_id}/file")
def get_evidence_file(case_id: str, item_id: str) -> FileResponse:
    return _ev_file(case_id, item_id, preview=False)


@app.get("/cases/{case_id}/evidence/{item_id}/preview")
def get_evidence_preview(case_id: str, item_id: str) -> FileResponse:
    return _ev_file(case_id, item_id, preview=True)


@app.delete("/cases/{case_id}/evidence/{item_id}")
def delete_evidence(case_id: str, item_id: str, confirm: bool = False) -> dict:
    """Delete an item and its files. Needs ?confirm=true (the UI asks first); the verdict recomputes without it."""
    if not confirm:
        raise HTTPException(status_code=400, detail="Deleting evidence needs confirm=true")
    try:
        ev_storage.delete(_dir(case_id), item_id)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None
    return {"deleted": item_id}


@app.put("/cases/{case_id}/evidence/{item_id}/annotation")
def put_evidence_annotation(case_id: str, item_id: str, body: dict[str, Any]) -> dict:
    """What the user confirmed about an item: photo tags, the police report's CR-3 fields, or the witness statement.
    Validated by the item's kind; the verdict recomputes from it (GET /verdict)."""
    from pydantic import ValidationError

    from .evidence.models import ANNOTATION_FOR

    d = _dir(case_id)
    try:
        it = ev_storage.get(d, item_id)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None
    model = ANNOTATION_FOR.get(it["kind"])
    if model is None:
        raise HTTPException(status_code=422, detail=f"A {it['kind'].replace('_', ' ')} is stored and listed only")
    try:
        ann = model.model_validate(body).model_dump(mode="json")
    except ValidationError as e:
        raise HTTPException(status_code=422, detail="; ".join(x["msg"] for x in e.errors())) from None
    return ev_storage.set_annotation(d, item_id, ann)


@app.post("/cases/{case_id}/evidence/{item_id}/prefill")
def post_evidence_prefill(case_id: str, item_id: str) -> dict:
    """Read a police report's text (PDF text layer, or on-device OCR of a photo/scan) and suggest the form's fields.
    Suggestions only: nothing is saved; the user confirms every field and then saves the annotation."""
    from .evidence import prefill

    d = _dir(case_id)
    try:
        it = ev_storage.get(d, item_id)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None
    if it["kind"] != "police_report" or not it.get("mime"):
        raise HTTPException(status_code=422, detail="Pre-fill reads police report files only")
    preview = ev_storage.file_path(d, it, preview=True) if it.get("preview") == "display.jpg" else None
    text, source = prefill.extract_text(ev_storage.file_path(d, it), it["mime"], preview)
    draft, fields = prefill.suggest(text)
    return {
        "text_source": source,
        "text": text,
        "draft": draft,
        "fields": fields,
        "note": "Suggestions only. Check each field against the report and confirm it; nothing is applied until you "
        "save.",
    }


@app.get("/cases/{case_id}/export")
def export_case(case_id: str, include_personal: bool = False) -> Response:
    """The case report as a ZIP, built here and downloaded by the user (nothing is sent anywhere). Personal data is
    redacted unless include_personal=true; exported photos never carry EXIF or GPS."""
    from .evidence import export

    d = _dir(case_id)
    meta = store.load_case(case_id).model_dump()
    verdict = verdicts.get_verdict(case_id).model_dump(mode="json")
    data = export.build(d, meta, verdict, include_personal)
    name = f"crashlens-{case_id}{'-with-personal-data' if include_personal else ''}.zip"
    return Response(
        data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'}
    )


@app.get("/evidence/cr3-codes")
def cr3_codes() -> dict:
    """The CR-3 code lists the police report form offers (code sheet CR-3CS 4/1/2023), and which rule each factor
    maps to."""
    from .evidence import cr3

    return {
        "factors": cr3.FACTORS,
        "weather": cr3.WEATHER,
        "light": cr3.LIGHT,
        "surface": cr3.SURFACE,
        "factor_rule": cr3.FACTOR_RULE,
        "source": "TxDOT, Texas Peace Officer's Crash Report - Code Sheet, Form CR-3CS 4/1/2023 (items 38, 40, 41, 45)",
    }


class _CrashTime(BaseModel):
    crash_time: str | None


@app.put("/cases/{case_id}/evidence-crash-time")
def put_crash_time(case_id: str, body: _CrashTime) -> dict:
    """The crash date and time (local, ISO) photos' EXIF times are compared with, when no confirmed police report
    gives one."""
    d = _dir(case_id)
    try:
        ev_storage.set_crash_time(d, body.crash_time)
    except ev_storage.EvidenceRejected as e:
        raise _ev_error(e) from None
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="The crash time isn't a valid date and time. Enter it again, for example 2026-11-20 08:15.",
        ) from None
    return {"crash_time": ev_storage.crash_time(d)}


# ---------------------------------------------------------------- realistic render (Slice R6)
@app.get("/cases/{case_id}/render")
def get_render(case_id: str) -> dict:
    d = _dir(case_id)
    info = render.read(d)
    info["available"] = render.blender_path() is not None
    return info


@app.post("/cases/{case_id}/render")
def post_render(case_id: str, view: Literal["chase", "aerial"] = "chase") -> dict:
    """Render the reconstructed scene in Blender (realistic replay video). Needs a finished analysis."""
    d = _dir(case_id)
    if not (d / "scene.json").is_file():
        raise HTTPException(status_code=409, detail="There is no reconstructed scene to render yet")
    if render.blender_path() is None:
        raise HTTPException(status_code=503, detail="Blender is not installed on the server")
    if not render.start(d, view):
        raise HTTPException(status_code=409, detail="A render is already running for this case")
    return render.read(d)


@app.get("/cases/{case_id}/render.mp4")
def get_render_video(case_id: str) -> FileResponse:
    p = _dir(case_id) / "render.mp4"
    if not p.is_file():
        raise HTTPException(status_code=404, detail="no render for this case")
    return FileResponse(p, media_type="video/mp4")


@app.get("/cases/{case_id}/lights")
def get_lights(case_id: str) -> dict:
    """Per-frame state of the light facing the camera car (what the detector read), for the timeline."""
    return _json_file(_dir(case_id), "lights.json", "signal readings")
