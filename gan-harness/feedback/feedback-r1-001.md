# Evaluation R1, iteration 001 (mode: code-only + live API, no browser)

Tests: backend 74 passed; frontend 43 passed; build + lint clean. No cap applied.
Live run (temp CRASHLENS_DATA_DIR, port 8765, server stopped, backend/data untouched): 10 s clip with shake at 3.2 s and a 10 s no-shake clip.

| Criterion | Weight | Score |
|---|---|---|
| Functionality | 0.40 | 7.0 |
| Spec fidelity | 0.25 | 8.0 |
| Craft | 0.20 | 7.5 |
| Design / UX | 0.15 | 7.0 |

**Weighted total: 7.4**  (PASS, threshold 7.0)

## Verified OK
- Upload 201, SHA-256 equals `shasum -a 256`; analyzing -> awaiting_impact; Range request returns 206 video/mp4; uppercase `.MOV` accepted.
- Rejects: .avi 415, junk bytes as .mp4 400 (dir removed), empty 400, bad enum/limit 422. Failed uploads leave no case dir.
- Impact bounds: -1, 99, NaN, "abc" all 422. Frame/thumb out of range 404, non-int 422, traversal 404.
- Confirm at 3.3 s on a 10 s clip gives 53 frames (clamped, 0.0 to 5.2 s), frames.json consistent. Confirm at 10 s gives 50 frames, clip_start 5.0. Re-confirm replaces frames.
- No-shake clip: auto_t null, visual score 2.5 vs threshold 8 (null path correct). `GET /cases` lists only real cases, no demo-left-turn. No DEMO default left in frontend source.

## Defects (most severe first)
1. api.py:~236 (confirm_impact) + pipeline/frames.py:25-31 — RACE: the status check is not atomic and all extract runs share one `frames.tmp`. Six concurrent POST /impact on one case all returned 200; the result was status `failed` ("frames.tmp -> frames: No such file"), no `frames/` dir, and a stale `frames.json` left behind that now points at missing files. Reproduced live. A double-click in the UI is enough to trigger it. Fix: per-case lock (or compare-and-set the status to `extracting` under a lock and 409 if already extracting; `extracting` is currently not blocked only because the check and write are separate), use a unique tmp dir per run (`frames.<uuid>.tmp`), and delete `frames.json` before swapping the directory.
2. frames.py:28-31 — swap is not atomic: rmtree(frames) then rename leaves a window where `/frames/{n}` returns 404 while the old frames.json is still served. Fix: write the manifest and dir together, or rename the old dir aside first.
3. components/FailedPanel.tsx + App.tsx:35 — a `failed` status after impact confirmation (extraction failure, like #1) gives the user only "home". The API allows re-confirm from `failed`, but the UI offers no retry, so the case is stuck. Fix: show a "Retry / pick impact again" button that opens ConfirmImpactScreen when video.json exists.
4. useStatus.ts / ingest.py — a server restart mid-run leaves status stuck in analyzing/extracting, and the client polls forever with no staleness signal (generator listed this as known). Fix: on startup mark non-resting stages with old `updated_at` as failed, or show "no progress for 30 s" in the UI.
5. ConfirmImpactScreen.tsx:37 / App.tsx:28 — after confirm, `restart()` keeps the stale `awaiting_*` status until the first poll returns, so the old screen flashes (the calibration screen with old frames on re-confirm). Fix: setStatus to the POST response (it returns Status) before restarting.
6. pipeline/impact.py:peak_time — onset dating: with shake at 3.2 s (3 frames, brightness flash) auto_t was 3.3 s, which is the loudest frame, not the first (0.1 s late, inside the ±0.2 tolerance but weaker than the docstring claims; the 0.5·zmax rule skips the lead-in when the exit frame is largest). Fix: also walk onset back to the first frame with z above the detection threshold.
7. api.py upload (LOW, accepted): chunked uploads without Content-Length are fully spooled by Starlette before the counted copy rejects them. Noted only.
8. store.py:list_cases — one corrupt case.json raises and 500s the whole list (and the Recent cases UI). Fix: skip and log invalid entries.
9. api.py:confirm_impact — `confirmed_t` is persisted before extraction succeeds; a failed extraction leaves impact.json confirmed with no frames. Cosmetic, tied to #1.

## Notes
- Hash-first chain, 10 fps half-open window, MAD-based jolt, null fallback, audio gated on ffmpeg all match B2-B4. Every artifact carries evidence_sha256. No user strings are joined into paths (indices into manifests).
- Polling lifecycle is clean: `alive` flag + timer cleared on unmount, stops at resting stages, 3-failure bailout, keyed by case.
- Contracts: schemas.py and types.ts appear in sync (add-only).
