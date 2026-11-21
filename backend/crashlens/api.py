"""FastAPI app. Run: backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --reload"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import store, verdicts
from .disputes import DisputeInvalid
from .schemas import CaseMeta, DisputeRequest, DisputeResponse, Scene, Verdict

app = FastAPI(title="CrashLens API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


def _not_found(case_id: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"case not found: {case_id}")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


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
