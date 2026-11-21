# Generator State — Iteration 001

## What Was Built
Backend: `crashlens/fault/{rules.yaml,rules.py,engine.py}` (declarative rules, pure scoring, range, § 33.001 recovery),
`disputes.py` (replay-from-originals semantics), `db.py` (SQLite, per-call path from CRASHLENS_DATA_DIR),
`verdicts.py` (orchestration), new endpoints in `api.py` (GET verdict, POST/DELETE disputes), Verdict models in `schemas.py`.
Frontend: Results screen (`App.tsx` + `components/*`), zustand replay store, `lib/track.ts` interpolation,
R3F replay (Road, Signal, Car, Trails, ImpactMarker, CameraRig with 4 modes), Timeline, SplitBar (tweened), RuleCards,
DisputeDialog (a11y modal), FactsTable, DisputeLog + Reset demo; types.ts / api.ts extended.

## Design decisions to review
- Optional conditions (green_arrow exception) add confidence to a rule only once their fact is contested/corrected.
  This is the only reading that gives both the spec's 0.80x0.85 = 0.68 baseline and the 0.56 / 0.24 dispute ladder.
- `fact_ids` of a rule include optional facts that were present (F4 on left_turn_yield) so they can be disputed from the card.
- Dispute comparison uses the fact's pre-contest confidence; a flip resets the contest state.
- A 0.9 measurement cannot be flipped by second_video (0.9 is not > 0.9): it is contested.

## Verification
- `cd backend && .venv/bin/pytest -q`: 30 passed. `cd frontend && npm test`: 22 passed. `npm run build`: green.
- curl against live API (temp data dir): baseline B 90.97 / A 9.03; user_word -> contested, F4 0.56, B 86.9;
  photo -> contested, 0.24, B 74.0; second_video -> flipped, A 100% (only unsafe_speed); bad evidence 422; unknown fact 404; DELETE -> 91/9.
- vite dev server serves 200 and proxies /api.

## Known Issues
- 3D scene not visually verified in a browser (no browser available); verified by tsc/build and pure-util tests only.
- Bundle is ~1.1 MB (three.js), no code splitting.
- Spec "enlarged by 2 sigma" implemented as +2 sigma on each side of the car rectangle.

## Dev Server
Stopped before finishing. `cd frontend && npm run dev`; API: `backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --port 8000`.
