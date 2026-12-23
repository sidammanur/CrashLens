# Development

Moved here from the README on 2026-12-23 (redesign Phase 3), unchanged.

## Run it

```bash
make setup   # Python 3.11 venv + npm install
make demo    # cached demo case: no GPU, no video processing, no API key
make dev     # real uploads, e.g. samples/left-turn/dashcam.mp4
```

Open http://localhost:5173 (API docs: http://localhost:8000/docs). In demo mode, open the case under
"Earlier cases". YOLO11s weights download to `backend/models/` on first detection. Realistic renders need
Blender 5.x (`/Applications/Blender.app` or `$CRASHLENS_BLENDER`).

## Test

```bash
make test    # backend pytest + frontend vitest (also run by GitHub Actions on every push)
make eval    # end-to-end accuracy vs ground truth on the rendered samples
```
