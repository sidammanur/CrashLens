# CrashLens

Dashcam clip → 3D crash replay → fault split citing Texas traffic statutes, with a live
dispute flow. Spec: `CrashLensPlan.pdf`.

> An evidence summary, not legal advice or an official fault determination.

## Layout

| Path | What |
|---|---|
| `backend/crashlens/schemas.py` | Locked JSON contracts (scene, facts, case). Mirrored in `frontend/src/types.ts`. |
| `backend/crashlens/api.py` | FastAPI app |
| `backend/fixtures/demo-left-turn/` | Hand-authored sample case (regenerate with `backend/scripts/make_sample_left_turn.py`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |

## Run

```bash
# backend (Python 3.11)
python3.11 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --reload --port 8000

# frontend
cd frontend && npm install && npm run dev   # http://localhost:5173/?cached=1
```

API docs: http://localhost:8000/docs

## Test

```bash
cd backend && .venv/bin/pytest
cd frontend && npm test
```
