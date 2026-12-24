# Licensing

Licence audit, 2026-12-11. **This is an engineering summary, not legal advice.** Ask a lawyer before you pick a licence
for anything commercial.

**Decision (2026-12-24): CrashLens is licensed under AGPL-3.0** (option A below), agreed by Siddharth Ammanur and Evan
Huang. `LICENSE` holds the full, unmodified text from gnu.org; copyright (C) 2026 Siddharth Ammanur and Evan Huang.
The detector is still Ultralytics YOLO11, which this licence matches. Third-party components keep their own licences.

Sources: the dependency data `make licenses` generates (`frontend/src/credits/licenses.json`, read from each
installed package's metadata), and the official pages linked below.

## What CrashLens uses, and what's restrictive

| Component | Licence | Kind | Where it's used |
|---|---|---|---|
| **Ultralytics** 8.3.120 (detector + tracker code) | **AGPL-3.0** ([LICENSE](https://github.com/ultralytics/ultralytics/blob/main/LICENSE)) | **strong copyleft, network clause** | runtime: detection and tracking |
| **YOLO11 weights** (`yolo11s.pt`, downloaded on first use) | **AGPL-3.0 or Ultralytics Enterprise** ([docs FAQ](https://docs.ultralytics.com/models/yolo11/): "YOLO11 models are provided under AGPL-3.0 and Enterprise licenses") | **strong copyleft** | runtime |
| ultralytics-thop 2.2.5 | AGPL-3.0 | strong copyleft | runtime, pulled in by Ultralytics |
| soxr 1.1.0 | LGPL-2.1-or-later | weak copyleft (library) | runtime, pulled in by librosa (audio impact cue) |
| certifi; tqdm | MPL-2.0; MPL-2.0 AND MIT | weak, file-level copyleft | runtime, indirect |
| imageio-ffmpeg 0.8.2 (dev only) | BSD-2-Clause; the FFmpeg binary it bundles has its own (LGPL or GPL) licence | dev tool, not shipped | `make eval-real` only |
| Every other runtime library (80 Python and 62 JavaScript packages in all; pypdf is BSD-3-Clause) | MIT, BSD, Apache-2.0, ISC, PSF, Zlib, CC0, public domain | permissive | see the Credits page |
| Kenney Car Kit models | CC0 1.0 | public domain | 3D replay |
| IBM Plex fonts (Fontsource packages) | SIL OFL 1.1 | permissive for fonts | bundled with the app; licence texts in `frontend/public/fonts/` |
| KITTI (raw + tracking) | CC BY-NC-SA 3.0 | **non-commercial, share-alike** | evaluation only, never redistributed |
| Texas statutes, TxDOT CR-3 code sheet / CR-100 | public government documents | n/a | rule citations, form field names |
| Apple Vision framework | macOS platform API (Apple's terms) | n/a | on-device text recognition, macOS |
| FFmpeg with libx264 (system `ffmpeg`, optional) | GPL-2.0-or-later as usually built with libx264 (FFmpeg itself is LGPL-2.1-or-later without GPL parts) | separate program, **not distributed** | runtime fallback: cropping a long recording when OpenCV has no H.264 encoder (Linux) |

The only strong copyleft is **Ultralytics (code and weights) and ultralytics-thop**. FFmpeg/libx264 (GPL) is not part of
CrashLens: when OpenCV can't write H.264 (the Linux `opencv-python` wheels ship without an encoder), CrashLens runs
the `ffmpeg` the user installed as a separate program (`crashlens/pipeline/video.py`, `_write_crop_ffmpeg`) and reads
the file it writes. Nothing is bundled or linked, so its licence doesn't extend to CrashLens; without it, cropping a
long recording stops with install instructions. The LGPL and MPL packages are
used unmodified, as separately installed libraries, which those licences allow in a program under any licence.

## What the AGPL-3.0 requires

1. **Distributing the code (a public GitHub repo counts as distribution).** AGPL-3.0 is GPL-3.0 plus a network
   clause. CrashLens imports `ultralytics` and calls it in the same Python process. The FSF treats that as one
   combined program, and the combined program can only be conveyed under AGPL-3.0 terms. CrashLens's own files can
   carry a compatible permissive licence (MIT and Apache-2.0 are both AGPL-compatible), but anyone who receives
   CrashLens together with Ultralytics gets the whole under the AGPL: full source, the licence text, no extra
   restrictions.
2. **Running it as a service (section 13).** If anyone modifies CrashLens (or Ultralytics) and lets other people use it
   over a network, for example a hosted website where people upload dashcam videos, they must offer those users the
   complete source of the version they run, under the AGPL. Running it privately on your own computer triggers
   nothing.
3. **The weights.** The YOLO11 docs say models trained from the pretrained checkpoints are AGPL-3.0 by default too. A
   fine-tuned detector doesn't escape the licence.
4. **Commercial use without the AGPL** needs an Ultralytics Enterprise licence (paid; "Request an Enterprise License
   for commercial use", [README](https://github.com/ultralytics/ultralytics)).

### What that means for the `LICENSE` choice

- **MIT or Apache-2.0** for the repo is allowed, but it describes only your own files. As long as the code imports
  Ultralytics, the program people actually run is bound by the AGPL. That's legal, but it can mislead readers who see
  "MIT" and assume they can embed CrashLens in a closed product.
- **AGPL-3.0** for the repo matches what the combined program is anyway, and keeps any hosted fork open.
- **Separately, KITTI is non-commercial.** The evaluation results and plots computed from it may not be used in
  commercial material, whatever licence you choose for the code.

## Options

**A. Licence the repo AGPL-3.0 (chosen, 2026-12-24).** It's the simplest and fully consistent: nothing else changes. The cost is that
companies that avoid the AGPL won't reuse the code, and a hosted version must publish its source.

**B. Switch to a permissively licensed detector.** CrashLens's own code could then be MIT or Apache-2.0 without
qualification. The ByteTrack tracker would also need a non-Ultralytics implementation; the original
[ByteTrack](https://github.com/ifzhang/ByteTrack) is MIT. Candidates, with published COCO numbers from each project's
own README (not comparable like-for-like: different hardware and settings, and some re-measured by third parties):

| Detector | Licence | Published COCO AP (val, 50-95) | Published speed | Notes |
|---|---|---|---|---|
| YOLO11s (current, for reference) | AGPL-3.0 / Enterprise | 47.0 | 2.5 ms, T4 TensorRT10 | [docs](https://docs.ultralytics.com/models/yolo11/) |
| RT-DETR-R18 / RT-DETRv2-S | Apache-2.0 | 46.5 / 48.1 | 217 FPS, T4 TensorRT FP16 | [repo](https://github.com/lyuwenyu/RT-DETR) |
| RF-DETR-N | Apache-2.0 | 48.4 | 2.3 ms, T4 TensorRT FP16 | [repo](https://github.com/roboflow/rf-detr); the Atto/Femto/Pico, XL/2XL and NAS models are under the Roboflow PML 1.0 instead (commercial self-hosting needs their Enterprise add-on) |
| D-FINE-S / D-FINE-N | Apache-2.0 | 48.5 / 42.8 | 3.49 ms / 2.12 ms, T4 TensorRT 10.4 FP16 | [repo](https://github.com/Peterande/D-FINE); its README warns that Objects365-pretrained checkpoints may carry Objects365's terms, so use COCO-only weights |
| YOLOX-S | Apache-2.0 | 40.5 | 9.8 ms, V100 | [repo](https://github.com/Megvii-BaseDetection/YOLOX) |

Expected impact on CrashLens: **not measured.** On published COCO numbers, RT-DETRv2-S, RF-DETR-N and D-FINE-S are
level with or slightly above YOLO11s, and YOLOX-S is clearly below. The speed figures are all NVIDIA GPU numbers; on an
Apple M-series Mac through PyTorch MPS, transformer-style detectors (RT-DETR, RF-DETR, D-FINE) may be slower than
YOLO11, which also has the Core ML path. Weights trained on COCO bring COCO's own terms: the annotations are CC BY 4.0
and the images come from Flickr under their individual licences. A switch would need `make eval`, `make eval-kitti`
and `make bench` rerun before claiming parity.

**C. Make YOLO an optional, separately installed detector.** Ship CrashLens without `ultralytics` in
`requirements.txt`, behind a small detector interface, and have the user install it (`pip install ultralytics`). This
keeps the repo's own distribution free of AGPL code. Whether a program designed around one specific AGPL library is
still a "combined work" when the user installs it is disputed (the FSF's view leans yes). A hosted service that
installs it is covered by section 13 either way. Cleanest when paired with a permissive default detector, as in B.

## Dataset attribution (KITTI, CC BY-NC-SA 3.0)

- **Attribution:** credit KITTI and cite the papers the authors ask for. The Credits page does, and so does the
  README's validation section: Geiger, Lenz, Stiller, Urtasun, "Vision meets Robotics: The KITTI Dataset", IJRR 2013,
  and Geiger, Lenz, Urtasun, "Are we ready for Autonomous Driving? The KITTI Vision Benchmark Suite", CVPR 2012, with
  the licence name and a link.
- **Non-commercial:** evaluation only, and no results from it in commercial material (stated in the README and here).
- **Share-alike:** applies to redistributed adaptations of the data. CrashLens never commits or redistributes KITTI
  frames, videos or labels (`backend/data/` is gitignored, and the degraded videos are made in a temporary folder that
  is removed after each run). Committed results are aggregate error statistics and plots.
- **Argoverse 2 Sensor Dataset:** used for evaluation only (validation logs, and its HD maps for the simulated clicks),
  CC BY-NC-SA 4.0 under the Argoverse terms of use; never redistributed, cited on the Credits page.
- **nuScenes:** not used. Waymo is excluded by your instruction: its licence rules out litigation-directed use.

## One related privacy note

Until 2026-12-11 the fonts loaded from Google Fonts, so opening the app contacted Google. They are now bundled
(Fontsource packages, OFL licence texts shipped in `frontend/public/fonts/`), and
`frontend/src/privacy/noExternalRequests.test.tsx` checks that the page, the styles and the code load nothing from
another origin and that opening a case only calls the app's own API.

## Data notes (moved from the README)

- The rendered samples in `samples/{left-turn,red-light,rear-end}` are generated by this repo's Blender scripts.
- YOLO11 weights are from Ultralytics (AGPL-3.0) and are downloaded, not redistributed.
- The 3D vehicle models the replay draws (`frontend/public/models/crashlens/`) are this project's own, built by
  `blender/build_replay_models.py`; sources and licences for every model file are in
  `frontend/public/models/LICENSES.md`.
- The CR-3 code lists in `backend/crashlens/evidence/cr3.py` are copied from TxDOT's CR-3 code sheet (4/1/2023).
- Evidence test fixtures are generated in code and marked "SAMPLE: NOT A REAL REPORT / NOT A REAL PHOTO"; no real
  document or photo is committed.
- Every library, model, asset, font, dataset and legal source is credited, with its licence, on the app's Credits
  page (`?page=credits`; regenerated from the manifests by `make licenses`, checked in CI).
