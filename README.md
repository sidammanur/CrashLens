# CrashLens

Dashcam clip → 3D crash replay → fault split citing Texas traffic statutes, with a live
dispute flow. Spec: `CrashLensPlan.pdf`.

> An evidence summary, not legal advice or an official fault determination.

## How it works

Upload → SHA-256 evidence hash → automatic impact time (camera jolt) → 10 fps frames around the impact →
YOLO11 + ByteTrack (vehicles, traffic lights, stop signs; light colour read per frame) → you drag four corners onto
one lane and tap the other car → homography, camera height and focal length, own-motion from the road surface,
Kalman + RTS trajectories → `scene.json` → measured facts with confidences → Texas rules (`fault/rules.yaml`) →
replay, fault split, rule cards, disputes. Blender renders a realistic replay on request.

## Layout

| Path | What |
|---|---|
| `backend/crashlens/schemas.py` | Locked JSON contracts (scene, facts, case, detections, calibration). Mirrored in `frontend/src/types.ts`. |
| `backend/crashlens/api.py` | FastAPI app |
| `backend/crashlens/pipeline/` | Stages: ingest, frames, perception, reconstruct, facts, run |
| `backend/crashlens/fault/` | Deterministic fault engine + `rules.yaml` |
| `blender/` | Procedural vehicles/road/signals; dashcam renderer, replay renderer, glTF export |
| `samples/` | Rendered dashcam clips with exact ground truth and accuracy scores ([details](samples/README.md)) |
| `backend/fixtures/demo-left-turn/` | Hand-authored test fixture (hidden unless `CRASHLENS_INCLUDE_FIXTURES=1`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |

## Run

```bash
# backend (Python 3.11)
python3.11 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --reload --port 8000

# frontend
cd frontend && npm install && npm run dev   # http://localhost:5173 — upload samples/left-turn/dashcam.mp4
```

API docs: http://localhost:8000/docs

YOLO11s weights download to `backend/models/` on first detection. Realistic renders need Blender 5.x
(`/Applications/Blender.app` or `$CRASHLENS_BLENDER`).

## Test

```bash
cd backend && .venv/bin/pytest
cd frontend && npm test
backend/.venv/bin/python backend/scripts/eval_samples.py --noise 1.5   # end-to-end accuracy vs ground truth
```
