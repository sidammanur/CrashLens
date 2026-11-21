# Slice R1 — Real video in: upload, evidence hash, impact, frames

Context: Slices 0–1 are committed (read `git log`, `gan-harness/spec-slice1.md`, and the code). The user has
redirected the product: **crashes must be reconstructed from real dashcam video; the hand-made left-turn case is
a test fixture only and must not appear in the app.** This slice is the first step of the real pipeline
(CrashLensPlan.pdf Step 1 + "Frontend" screens 1 and 3). Later slices: R2 calibration + YOLO, R3 reconstruction,
R4 facts, R5 right-of-way readability, R6 Blender.

Environments as before (`backend/.venv` Python 3.11 now also has opencv-python 4.11, librosa 0.11, scipy, numpy).
**ffmpeg is NOT installed** — the audio impact cue must be optional (use it only if `shutil.which("ffmpeg")`).
**Do NOT git commit / git add.** Locked contracts (`schemas.py`, `types.ts`): add only, keep in sync.
Never write into `backend/data/` from tests (conftest already redirects `CRASHLENS_DATA_DIR` to a tmp dir).

## B1. Fixture visibility
- `store.list_cases()` and case lookup must ignore `backend/fixtures/` unless `CRASHLENS_INCLUDE_FIXTURES=1`.
  `backend/tests/conftest.py` sets it so existing engine/dispute tests keep passing unchanged.
- The frontend no longer defaults to `demo-left-turn`; remove `DEMO_CASE` defaulting and the `?cached=1` → demo mapping.

## B2. Upload — `POST /cases` (multipart)
Fields: `video` (file), `location_type` (enum from CaseMeta), `user_vehicle` (A|B, default A),
`description` (≤ 2000 chars, default ""), optional `posted_limit_mph` (5–85), `weather` (≤ 40 chars), `surface` (dry|wet).
- Accept `.mp4` / `.mov` only (check extension AND that OpenCV can open it and read ≥ 1 frame). Max 200 MB
  (enforce while streaming — never read the whole upload into memory), max duration 65 s.
- **Hash first** (spec 1.2): compute SHA-256 over the raw bytes while streaming them to
  `data/cases/<case_id>/original<ext>`; record `received_at` (UTC ISO-8601 `Z`) at first byte.
- `case_id`: `secrets.token_hex(6)` (must match the store's case-id regex). Write `case.json` (CaseMeta, `sample=false`).
- Returns `201 {case_id, evidence_sha256, received_at}`. Bad type/size/duration → 4xx with a clear message;
  partial files are deleted on failure.
- Then start ingest (B3) in the background (a thread or FastAPI BackgroundTasks; must not block the response).

## B3. Ingest stage — `backend/crashlens/pipeline/ingest.py` (pure functions + a runner)
1. Probe: fps, frame count, duration, width, height → `video.json`.
2. **Impact estimate** (spec 1.3): (a) visual jolt = mean absolute difference of consecutive downscaled (e.g. 160 px wide)
   grayscale frames; impact candidate = the frame where a robust z-score (median/MAD) peaks above a threshold;
   (b) audio onset via librosa `onset_strength` if ffmpeg is available (extract mono wav to the case dir), else skipped;
   combine: earliest time where both agree within 0.5 s, else the visual estimate, else the audio, else `null`.
   Save `impact.json {"auto_t": float|null, "signals": {"visual": {...}, "audio": {...}|null}, "confirmed_t": null}`.
3. **Scrub strip**: JPEG thumbnails (≈ 320 px wide) at 2 fps over the whole clip → `thumbs/NNNN.jpg` + list in `video.json`,
   so the UI can show a scrubber without streaming the video.
4. Status file `status.json {stage, percent, message, updated_at}`; stages for this slice:
   `uploaded → analyzing → awaiting_impact → extracting → awaiting_calibration` and `failed` (with message).
   Write status atomically (write temp + rename). Future stages (later slices) will append
   `detecting, tracking, reconstructing, judging, done` — define them in the enum now.

## B4. Confirm impact + extract frames
- `POST /cases/{id}/impact {t: float}` — user confirms or overrides the impact time (0 ≤ t ≤ duration). Stores
  `confirmed_t`, then (background) extracts frames for `[t − 5 s, t + 2 s]` clamped to the clip, **resampled to 10 fps**
  (spec 1.4): `frames/NNN.jpg` (full resolution, JPEG q≈90) + `frames.json`
  `{"evidence_sha256", "fps": 10, "clip_start_s", "impact_t_clip", "source_fps", "frames": [{"i", "t", "src_t", "file"}]}`
  where `t` is time within the extracted clip and `src_t` within the original. Re-confirming replaces frames.
  Then status → `awaiting_calibration`.
- Every artifact JSON carries `evidence_sha256` (spec 1.2 chain).

## B5. Read endpoints
- `GET /cases/{id}/status` → status.json.
- `GET /cases/{id}/video` → the original file (correct content-type; support HTTP Range so `<video>` can seek —
  Starlette `FileResponse` handles Range in recent versions; verify).
- `GET /cases/{id}/video-info` → video.json + impact.json merged.
- `GET /cases/{id}/thumbs/{n}` and `GET /cases/{id}/frames/{n}` → JPEG; `n` must be a non-negative int within range
  (no path joins on raw user strings).
- `GET /cases` lists only real cases (newest first).

## F1. Screens (single-page; choose screen from `?case=` + status)
1. **Upload** (no `?case`): drag-and-drop or picker (mp4/mov), the four questions from spec 1.1
   (location type, which vehicle is yours — default "the one with the camera (A)", free-text description,
   optional limit/weather/surface). Client-side checks (type, ≤ 200 MB). Upload with progress (XMLHttpRequest
   `upload.onprogress`), then navigate to `?case=<id>` via `history.pushState`. Show the SHA-256 once returned.
   Also a "Recent cases" list from `GET /cases`.
2. **Processing**: poll `GET /status` every 1 s (stop polling on unmount / terminal states); progress bar + stage name.
3. **Confirm impact** (status `awaiting_impact`): the original video (`<video src=/api/cases/id/video controls>`)
   plus the thumbnail strip as a scrubber with the auto-detected impact marked; "Use detected impact (t = 4.3 s)" and
   "Set impact to current time" buttons → `POST /impact`. If `auto_t` is null say so and require a manual pick
   (spec: "Always offer this").
4. **Awaiting calibration**: confirmation that 70 frames are ready (show first/impact/last frame), evidence hash, and
   a clear note "Calibration (4-point road tool) arrives in the next slice". Do not fake later stages.
5. Results screen from Slice 1 is reached only when a case has `scene.json` + facts (not yet for real cases);
   keep the component, don't delete it.
- Header on every screen: CrashLens + case id + SHA-256 when known. Keep the dark style and A-blue/B-red tokens.

## Tests required
- Backend: generate synthetic test videos with `cv2.VideoWriter` (mp4v) in a tmp dir — e.g. 8 s at 30 fps of a
  textured road with a moving rectangle and a **sudden 3-frame shake/flash at t = 5.0 s**. Assert: upload returns
  201 + correct SHA-256 (compare to hashlib on the same bytes); visual impact estimate within ±0.2 s of 5.0;
  confirm impact → exactly 70 frames (or clamped count near clip edges) at 10 fps with correct `src_t`;
  status transitions; rejects: wrong extension, non-video bytes renamed .mp4, too large (monkeypatch the limit),
  too long (monkeypatch), bad `t`; frame/thumb index out of range → 404; video Range request → 206;
  fixtures hidden without the env flag; audio path skipped cleanly without ffmpeg.
- Frontend: upload form validation + payload (mock XHR), screen selection by status, polling stops on unmount,
  impact confirm posts the right `t`.
