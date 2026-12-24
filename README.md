# CrashLens

CrashLens takes a crash video from one dashcam, works out where both cars were and how fast they were going, and
checks that against Texas traffic law.

![The red-light sample in Compare mode: the dashcam footage on the left, the 3D reconstruction from the same seat on the right](docs/img/compare.png)

The public site at [sidammanur.github.io/CrashLens](https://sidammanur.github.io/CrashLens/) plays the samples.
Analyzing your own video needs the local app below, and the clip never leaves your computer.

> An evidence summary for one crash. It isn't legal advice or an official fault determination.

CrashLens started at HackTX, as an idea our team came up with on the spot. I kept building it afterward to see how
much one ordinary dashcam can really tell you about a crash.

## How it works

You drop in one clip and confirm the moment the cars hit. CrashLens follows both cars around the crash. You drag
four corners onto your lane's paint, and since lane width and dash length are standard, that turns pixels into road
distances. Each car's positions give its path and speed.

From the paths it measures facts with their error, such as speed against the limit or the light at the stop
line. Rules citing the Texas Transportation Code read those facts; each applies only if it still holds with the
fact moved by twice its error. Otherwise you get "no verdict" instead of a guess. Dispute any fact and the split is
worked out again.

Pipeline, rules and code layout: [docs/architecture.md](docs/architecture.md).

## How accurate it is

| What was measured | Error |
|---|---|
| Camera car speed, lane corners clicked by hand (simulated clicks, Argoverse 2) | 16.9 % median |
| Camera car speed, corners found automatically | about 30 % median (KITTI 29.2 %, Argoverse 2 29.9 %) |
| Camera car speed, true camera calibration (best case) | 12.8 % to 13.1 % median |
| Wrong driver named, 3,200 trials: 16 rendered crashes, 200 noise variations each, clicked calibration (`results/fault_noise_45e2753.md`) | 6 (0.19 %) |
| No verdict given in the same 3,200 trials | 2,461 |

The clicks were simulated on real driving video and the crashes were rendered in Blender, so none of these numbers
comes from a real crash with a known outcome. Rear-ends sometimes charge the car ahead with an unsafe lane change
([known limitation](docs/results.md#known-limitation)). Every number, with its command and results file, is in
[docs/results.md](docs/results.md).

## Run it

```bash
make setup   # Python 3.11 venv and npm install
make demo    # opens the left-turn sample's result: no GPU, no video processing, no API key
make dev     # the full app: localhost:5173 opens on "Drop a clip here"
```

`make test` runs the tests and `make eval` the accuracy check. More in [docs/development.md](docs/development.md).

## What it can't do

It handles two vehicles, one forward-facing camera and Texas statutes. It needs visible lane markings, and accuracy
was measured in daylight on dry roads. Rear-facing cameras and footage from a car that wasn't in the crash are
refused. The full list is in [docs/limitations.md](docs/limitations.md).

## Team and contributions

Built by Siddharth Ammanur at HackTX and afterward: the video pipeline, 3D reconstruction, fault rules, app and
accuracy testing. Richard Huang and Daniel Deng were his HackTX teammates. Evan Huang helped review bug fixes.

## Data and licenses

CrashLens is licensed under the [GNU AGPL-3.0](LICENSE).
Copyright (C) 2026 Siddharth Ammanur and Evan Huang.

Every library, model, font, dataset and legal source is credited with its licence on the Credits page
(`?page=credits`). YOLO11 weights come from Ultralytics (AGPL-3.0) and are downloaded, not redistributed. Licence
notes: [docs/licensing.md](docs/licensing.md).
