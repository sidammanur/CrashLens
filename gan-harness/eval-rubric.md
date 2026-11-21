# Evaluation rubric — Slice 1

Eval mode: **code-only + live API**. You have no browser MCP. Do this:
1. `cd backend && .venv/bin/pytest -q` and `cd frontend && npm test && npm run build`. Any failure caps Functionality at 4.
2. Start the API (`backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --port 8000`, background,
   with `CRASHLENS_DATA_DIR` set to a temp dir) and exercise it with curl: GET verdict (expect B ≈91% / A ≈9%),
   POST the three demo disputes on F4 from spec B3 (user_word → photo → second_video) and check the split
   after each (≈87%, ≈74%, A 100%), bad evidence_type → 422, unknown fact → 404, DELETE resets to 91/9.
   Stop the server afterwards.
3. Read the frontend code against spec F1 item by item (3D components, coordinate mapping, timeline, split
   animation, rule cards, dispute dialog, facts table, dispute log, a11y). `npm run dev` + `curl localhost:5173`
   to confirm it serves.
4. Read the backend for correctness vs spec B1–B3 and for security (parameterized SQL, no eval, path safety,
   input validation).

Score each criterion 1–10. Weighted total = Σ weight × score.

| Criterion | Weight | 10 looks like |
|---|---|---|
| **Functionality** | 0.40 | Every endpoint and every demo number in spec B2/B3 reproduces exactly; every F1 feature present and wired to the real API; tests green; build green. |
| **Spec fidelity (fault engine)** | 0.25 | Rules YAML matches the B1 table exactly; scoring, range, recovery, dispute semantics match B2/B3; nothing invented (no LLM, no fake 50/50). |
| **Craft** | 0.20 | Small focused modules, typed (Pydantic / TS strict, no `any`), pure engine, meaningful tests (not snapshot spam), clear errors, no dead code, schemas.py and types.ts in sync. |
| **Design / UX** | 0.15 | Results screen reads instantly: replay dominant, split + 50% line obvious, rule cards scannable, dispute flow is 3 clicks, consistent A-blue/B-red, accessible labels and focus handling. |

Pass threshold: **7.0**. In feedback, list concrete defects as `file:line — problem — fix`, most severe first.
Write `gan-harness/feedback/feedback-NNN.md` with a score table and the weighted total on a line
`**Weighted total: X.X**`.
