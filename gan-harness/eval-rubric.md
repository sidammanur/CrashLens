# Evaluation rubric — Slice R1

Eval mode: code-only + live API (no browser). Steps:
1. `cd backend && .venv/bin/pytest -q`; `cd frontend && npm test && npm run build`. Any failure caps Functionality at 4.
2. Generate a synthetic test video yourself (cv2.VideoWriter, 8 s, shake at t=5.0 s) in a temp dir. Start the API with
   a temp `CRASHLENS_DATA_DIR`, then with curl: upload it (check 201, SHA-256 equals `shasum -a 256` of the file),
   poll status to `awaiting_impact`, read video-info (auto_t ≈ 5.0), GET video with a Range header (expect 206),
   confirm impact, poll to `awaiting_calibration`, check 70 frames at 10 fps exist and frames.json is consistent,
   fetch a frame and an out-of-range frame (404). Try rejects (wrong ext, junk bytes as .mp4). Confirm
   `GET /cases` does not list `demo-left-turn`. Stop the server.
3. Read the frontend against spec F1 (all screens, polling lifecycle, upload progress, a11y labels).
4. Read the backend for correctness vs B1–B5 and security (streaming size cap, no path joins on user strings,
   atomic status writes, cleanup on failure, background work not blocking requests).

| Criterion | Weight | 10 looks like |
|---|---|---|
| Functionality | 0.40 | Every endpoint and transition works on a real file end to end; tests + build green. |
| Spec fidelity | 0.25 | Hash-first chain, 10 fps window, impact signals and fallback exactly as B2–B4; demo case gone from the app. |
| Craft | 0.20 | Small modules, typed, pure pipeline functions, meaningful tests, clean errors, contracts in sync. |
| Design / UX | 0.15 | Upload → processing → impact confirmation flows obviously; honest about what's not built yet. |

Pass threshold 7.0. Write `gan-harness/feedback/feedback-r1-NNN.md` with a score table, `**Weighted total: X.X**`,
and defects as `file:line — problem — fix`, most severe first.
