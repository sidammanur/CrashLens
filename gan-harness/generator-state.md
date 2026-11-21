# Generator State — Slice R1, Iteration 001

## What Was Built
- Backend: POST /cases (streamed SHA-256 first, validation, cleanup), ingest (probe, jolt scan, 2 fps thumbs, impact
  estimate with optional audio), POST /cases/{id}/impact + 10 fps frame extraction, status/video/video-info/frames-info/
  thumbs/frames endpoints, fixtures hidden unless CRASHLENS_INCLUDE_FIXTURES=1.
- Modules: crashlens/uploads.py, pipeline/{status,impact,video,ingest,frames}.py; schemas.py + types.ts extended (add-only).
- Frontend: Upload, Processing, Confirm-impact, Awaiting-calibration, Failed screens; ResultsScreen extracted from App;
  no default demo case; useStatus polling hook (1 s, stops on resting stage/unmount).

## Tests
- Backend 74 (44 old + 30 new); frontend 43 (27 old + 16 new); build + lint clean.

## Known Issues
- Starlette spools the multipart body before the handler; size is capped by Content-Length middleware plus a counted
  copy, but a chunked upload with no Content-Length is spooled before being rejected.
- Audio cue untested live (no ffmpeg); skipped path is tested.
- Ingest/extract run in Starlette BackgroundTasks (in-process); a server restart mid-run leaves status stuck.

## Dev Server
- Not left running (stopped after live verification). Command: backend/.venv/bin/uvicorn crashlens.api:app --port 8000
