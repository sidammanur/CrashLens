# Microbenchmarks

Isolated timings used for the Amdahl's-law predictions in `docs/perf-notes.md`, committed exactly as they were run.
Run from `backend/` with `PYTHONPATH=. .venv/bin/python scripts/microbench/<file>`.

| Script | Measures | Used in |
|---|---|---|
| `yolo_device.py` | YOLO11s per-frame time, MPS vs CPU | (b) |
| `yolo_batch.py` | per-frame time at batch 1/2/4/8/16 | (c) |
| `coreml_units.py` | Core ML per compute unit + agreement with PyTorch (edit the unit loop to run one unit per process) | (d) |
| `projection_and_ego_scale.py` | looped vs vectorised box projection; windowed tracker at scale 1.0 vs 0.5 | (e), (f) |
| `integrator.py` | own-speed integrator before (f94595f) vs after the robust fit | Section 2 accuracy fixes |

These are isolated measurements; the pipeline numbers come from `make bench` / `make bench-rr`. Entry (d) and (f)
in the notes show how far an isolated number can be from its effect inside the pipeline.
