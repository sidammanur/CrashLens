# CrashLens

Turns a dashcam clip into a 3D crash replay and a fault split where every percentage point traces to a measured
fact and a Texas traffic statute, with a live dispute flow. Engineering project; spec: `CrashLensPlan.pdf`.

<!-- [demo GIF]  [Watch the 90 s demo](link)  [CI badge] : add once the demo video is recorded and CI has run -->

> An evidence summary, not legal advice or an official fault determination.

## What it does

- **Reconstructs the crash in 3D** from a single dashcam video: four clicks on one lane give a ground-plane
  homography, and the pipeline recovers both vehicles' paths and speeds in metres.
- **Assigns fault with rules, not a black box:** measured facts (speed, light state at the stop line, left turn,
  time-to-collision, following gap) go through a deterministic rule set citing Texas statutes. No evidence for a
  primary violation means "insufficient evidence", never a made-up 50/50.
- **Lets you dispute it:** challenge any fact and the split is recomputed live, with an uncertainty range.

## How it works

| # | Stage | What happens |
|---|---|---|
| 1 | Ingest | SHA-256 evidence hash; impact time from the camera jolt; recordings over 45 s are cropped to the crash |
| 2 | Frames | 10 fps frames around the impact; hood/dashboard rows masked out |
| 3 | Detection | YOLO11 + ByteTrack for vehicles, traffic lights and stop signs; light colour read from the lit lamp |
| 4 | Reconstruction | Homography, camera height and focal length; own speed from lane markings sliding past (line-scan speedometer) with optical-flow fallback; Kalman + RTS smoothing; impact typed from footprint contact |
| 5 | Facts | Each fact carries a confidence and the method that produced it |
| 6 | Fault | `backend/crashlens/fault/rules.yaml` → split, uncertainty band, rule cards, disputes |

A Blender renderer (`blender/`) produces a realistic replay on request.

**Pixels to metres.** A flat-road homography from the four lane corners maps the *bottom centre* of each
vehicle box (where the tyres meet the road) to the ground plane. Depth error grows with distance squared, so
facts only use samples the tracker is confident about.

## Results

### Synthetic (measured)

Measured on **3 synthetic rendered clips** (left turn, red light, rear-end; `samples/`), each scored with 3
click-noise seeds per noise level, so 9 runs per row. These are clean Blender renders with exact ground truth,
**not real-world accuracy**: no rain, glare, night, blur, rolling shutter, compression or lens distortion. Full
method and per-clip numbers in [samples/README.md](samples/README.md).

| Simulated click noise | Correct verdicts | A speed error (median per clip) | Impact time error | Fact mismatches |
|---|---|---|---|---|
| ±1.5 px | 9/9 | 4.0–6.2 % | 0.04–0.05 s | 0 |
| ±3.0 px | 9/9 | 6.4–8.4 % | 0.05–0.24 s | 2 minor |

### Real-world (pending)

No real-world accuracy number exists yet. The harness is ready (see Validation): own-speed error against KITTI
raw GPS/IMU and against an OBD-II speed log. Results will be written to `results/` with the git SHA they came
from. Until then, treat the synthetic numbers as an upper bound on accuracy.

The development real clips are not in this repo (no redistribution rights, see
[samples/README.md](samples/README.md)); their results were hand-checked, not measured.

## Performance

Every analysis writes per-stage wall-clock times to `timings.json` in the case folder (frame extraction, crop,
detection and tracking, reconstruction, facts), with the machine and Python version. A baseline and speedup
table will go here once measured (fixed 5-clip set, median of 5 runs).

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

## Limitations

- One forward camera; the other car must be visible and on the same flat road plane.
- Daylight, dry, rendered clips only for measured accuracy; night, rain glare and heavy occlusion are untested.
- Needs visible lane markings for calibration; roads without dashes fall back to an assumed lens angle.
- Light colour is reported only when the lamp is large enough to read; otherwise "not seen".
- Texas statutes only.

## Layout

| Path | What |
|---|---|
| `backend/crashlens/schemas.py` | Locked JSON contracts (scene, facts, case, detections, calibration). Mirrored in `frontend/src/types.ts`. |
| `backend/crashlens/api.py` | FastAPI app |
| `backend/crashlens/pipeline/` | Stages: ingest, frames, perception, reconstruct, facts, run |
| `backend/crashlens/fault/` | Deterministic fault engine + `rules.yaml` |
| `blender/` | Procedural vehicles/road/signals; dashcam renderer, replay renderer, glTF export |
| `samples/` | Rendered dashcam clips with exact ground truth and accuracy scores |
| `backend/fixtures/demo-left-turn/` | Cached demo case (shown with `make demo`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |

## Team and contributions

<!-- TODO: list each teammate and the stages they built; mark later solo work (validation, performance). -->

## Disclaimer

An engineering project. The fault split is not legal advice, not a substitute for an attorney, and not an
official fault determination.

## Data and licenses

The rendered samples in `samples/{left-turn,red-light,rear-end}` are generated by this repo's Blender scripts.
YOLO11 weights are from Ultralytics (AGPL-3.0) and are downloaded, not redistributed.
<!-- TODO: source and license of samples/real clips; project license once agreed with the team. -->
