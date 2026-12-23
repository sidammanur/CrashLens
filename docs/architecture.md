# Architecture

Moved here from the README on 2026-12-23 (redesign Phase 3), unchanged.

## What it does

- **Reconstructs the crash in 3D** from a single dashcam video: four clicks on one lane give a ground-plane
  homography, and the pipeline recovers both vehicles' paths and speeds in metres.
- **Assigns fault with rules, not a black box:** measured facts (speed, light state at the stop line, left turn,
  time-to-collision, following gap) go through a deterministic rule set citing Texas statutes. No evidence for a
  primary violation means "insufficient evidence", never a made-up 50/50.
- **Lets you dispute it:** challenge any fact and the split is recomputed live, with an uncertainty range.
- **Knows what each vehicle is:** compact/sedan, SUV, pickup, van, box truck, semi tractor, semi with trailer, bus or
  motorcycle sets the vehicle's footprint, the camera-height prior (a truck cab camera can sit ~4 m up), braking
  for the stopping distance, and its 3D model. A's type is asked at upload; B's is suggested from the detector and
  the user confirms or changes it. Changing a type later re-runs only what depends on it.
- **Takes outside evidence without letting it overrule the video:** a police crash report (Texas CR-3 fields),
  photos (damage, signs, road condition), witness statements, a second video or other documents. Annotated evidence
  fills what the video can't see, corroborates it, or is shown as a conflict with both values; uploads stay on this
  machine.

## How it works

| # | Stage | What happens |
|---|---|---|
| 1 | Ingest | SHA-256 evidence hash; impact time from the camera jolt; recordings over 45 s are cropped to the crash |
| 2 | Frames | 10 fps frames around the impact; hood/dashboard rows masked out |
| 3 | Detection | YOLO11 + ByteTrack for vehicles, traffic lights and stop signs; light colour read from the lit lamp |
| 4 | Reconstruction | Homography, camera height and focal length; own speed from lane markings sliding past (line-scan speedometer) with optical-flow fallback; Kalman + RTS smoothing; impact typed from footprint contact |
| 5 | Facts | Each fact carries a confidence and the method that produced it |
| 6 | Fault | `backend/crashlens/fault/rules.yaml` → split, uncertainty band, rule cards, disputes |

```mermaid
flowchart LR
    V[Dashcam video] --> I[1 Ingest<br/>SHA-256, jolt scan,<br/>crop long clips]
    I --> F[2 Frames<br/>10 fps around impact,<br/>hood mask]
    F --> D[3 Detection<br/>YOLO11 + ByteTrack,<br/>light colour]
    D --> C{{User: 4 lane corners<br/>+ tap other car}}
    C --> R[4 Reconstruction<br/>homography, own-motion,<br/>Kalman/RTS, impact]
    R --> X[5 Facts<br/>value + confidence<br/>+ method]
    X --> K[6 Fault rules<br/>rules.yaml, Texas statutes]
    K --> O[Split + range,<br/>rule cards, disputes]
    R --> S[(scene.json)]
    S --> W[3D replay<br/>three.js / Blender]
    O -. dispute a fact .-> K
```

A Blender renderer (`blender/`) produces a realistic replay on request.

**Vehicle types.** One config, `backend/crashlens/vehicle_types.yaml`, defines each type's length, width, height,
ground-contact-to-centre offset, camera-height prior, braking range and 3D model, each value with its source or a
stated assumption. Heavy vehicles brake less hard, and a stopping-distance answer that flips inside the type's braking
range loses confidence. A semi with trailer is one rectangle; when it turns, facts using its footprint or rear
position lose confidence and the report says why. The Texas statutes the rules encode were checked for type-specific
provisions (`fault/statutes/tx_transp_vehicle_types.md`): none changes a rule.

**Outside evidence.** Each file is hashed (SHA-256) and stamped when it arrives, typed by content (PDF, JPEG, PNG,
HEIC, kept as uploaded and converted to JPEG for display; MP4/MOV for a second video), with size limits per file and
per case. Nothing is interpreted automatically: the user annotates.
- Photos: damage clicked on a car diagram (corroborates or contradicts the video's contact point), signs and signals
  and the approach they govern (fills signage the dashcam couldn't see, such as a posted limit), road condition
  (feeds the stopping-distance friction). EXIF time is shown next to the crash time and flagged beyond 24 h.
- Police report: a form on the Texas Peace Officer's Crash Report (CR-3), with the field names from TxDOT's CR-100
  instructions and the code lists from the CR-3 code sheet (4/1/2023). Units are mapped to A and B by the user. The
  report's text (PDF text layer or on-device OCR) can pre-fill the form; every field is confirmed by the user.
- Witness statements: where they were, what they saw, which vehicle did what, and the full text.

Evidence facts carry their source and a confidence (officer's finding 0.75, citation 0.8, photo 0.7, witness 0.6).
They fire a rule only where the video can't judge it, and every such rule card says "based on police report, not
measured from video" (a citation adds "a citation is not a civil fault finding"). Where the video measured
otherwise, the evidence is a conflict with both values; the video's value stays unless the user disputes it with
that evidence. Evidence alone never gives a confident split: the range then spans 50% and the verdict is low
confidence. The exported report lists every item with its hash; personal data (names, dates of birth, addresses,
licence, plate and citation numbers) is redacted by default, and exported photos never carry EXIF or GPS.

**Pixels to metres.** A flat-road homography from the four lane corners maps the *bottom centre* of each
vehicle box (where the tyres meet the road) to the ground plane. Depth error grows with distance squared, so
facts only use samples the tracker is confident about.

## Layout

| Path | What |
|---|---|
| `backend/crashlens/schemas.py` | Locked JSON contracts (scene, facts, case, detections, calibration). Mirrored in `frontend/src/types.ts`. |
| `backend/crashlens/api.py` | FastAPI app |
| `backend/crashlens/pipeline/` | Stages: ingest, frames, perception, reconstruct, facts, run |
| `backend/crashlens/fault/` | Deterministic fault engine + `rules.yaml`; statute texts in `fault/statutes/` |
| `backend/crashlens/vehicle_types.yaml` | Every vehicle type's dimensions, camera-height prior and braking (its 3D model: `frontend/src/config/vehicleModels.ts`) |
| `backend/crashlens/evidence/` | Outside evidence: storage and hashing, CR-3 codes, annotations, facts, pre-fill, export |
| `blender/` | Procedural vehicles/road/signals; dashcam renderer, replay renderer, glTF export |
| `samples/` | Rendered dashcam clips with exact ground truth and accuracy scores |
| `backend/fixtures/demo-left-turn/` | Hand-made results-only case, used by the backend tests |
| `backend/fixtures/sample-left-turn/` | The left-turn sample's exact-click run (opened by `make demo`) |
| `frontend/` | React + Vite + TS + Tailwind + react-three-fiber |
