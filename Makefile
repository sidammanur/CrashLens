# CrashLens: one-command setup, demo, tests and evaluation.
#   make setup   install backend (Python 3.11) and frontend dependencies
#   make demo    run the app on the left-turn sample's real result (no GPU, no video processing, no API key)
#   make dev     run the app for real uploads
#   make test    backend + frontend tests
#   make lint    ruff (backend, blender) + eslint (frontend)
#   make licenses   regenerate the Credits & licenses data from the dependency manifests (CI: licenses-check)
#   make eval    end-to-end accuracy against the rendered ground-truth samples (results/ with the git SHA)
#   make eval-real   real-world measurement accuracy on labelled driving data (eval-kitti; eval-av2 once downloaded)
#   make eval-fault-noise PAIRS=...   verdicts on the rendered samples with that measured error injected
#   make kitti-download ARGS="--accept-license --tracking" / eval-kitti / eval-kitti-raw / eval-obd   (README, Validation)

PY ?= python3.11
VENV := backend/.venv
BIN := $(VENV)/bin

.PHONY: setup demo dev build check-samples check-harness check-local-clips test lint eval eval-sweep bench profile coreml-export bench-ladder bench-rr eval-real eval-kitti eval-kitti-raw eval-av2 eval-fault-noise eval-real-plots av2-download licenses licenses-check eval-obd kitti-download diagnose-stall debug-case debug-sample test-local eval-overlay e2e

setup:
	test -d $(VENV) || $(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r backend/requirements.txt
	cd frontend && npm ci

demo:
	@echo "Opening the left-turn sample's result: http://localhost:5173/?case=sample-left-turn"
	CRASHLENS_INCLUDE_FIXTURES=1 $(BIN)/uvicorn crashlens.api:app --app-dir backend --port 8000 & \
	cd frontend && npx vite --port 5173 --open '/?case=sample-left-turn'; kill %1

dev:
	$(BIN)/uvicorn crashlens.api:app --app-dir backend --reload --port 8000 & \
	cd frontend && npx vite --port 5173; kill %1

# End-to-end: the real app and API on a temporary data folder (frontend/e2e/serve-backend.sh); fails on console errors,
# dead buttons and missing loading states. Needs `npx playwright install chromium` once.
e2e:
	cd frontend && npx playwright test

# The production build, then the check that no local-only real clip (backend/data/local-samples/) is in it or in git
build:
	cd frontend && npm run build
	$(BIN)/python backend/scripts/sample_viewer.py --check-leaks

# The samples the site ships match a fresh pipeline run (caption, abstention, verdict, reconstruction, error): slow
check-samples:
	cd backend && CRASHLENS_SAMPLE_CHECK=1 .venv/bin/python -m pytest -q tests/test_samples_match_pipeline.py

# The noise harness against its committed 153-row snapshot (about 6 min; needs the local KITTI/AV2 pairs). A change
# is published only by a deliberate `backend/scripts/harness_snapshot.py --update results/fault_noise_<sha>.json`.
HARNESS_PAIRS ?= $(CURDIR)/backend/data/eval_real/kitti_test_1229a02/pairs.json
HARNESS_CLICKED ?= $(CURDIR)/backend/data/eval_real/av2_ideal_jitter3_fbe51b7/pairs.json
check-harness:
	cd backend && .venv/bin/python scripts/eval_fault_noise.py --pairs $(HARNESS_PAIRS) --trials 200 --clicked-pairs $(HARNESS_CLICKED)
	cd backend && .venv/bin/python scripts/harness_snapshot.py --check-head

check-local-clips:
	$(BIN)/python backend/scripts/sample_viewer.py --check-leaks

test:
	cd backend && .venv/bin/python -m pytest -q
	cd frontend && npx vitest run

licenses:
	$(BIN)/python backend/scripts/licenses.py

licenses-check:
	$(BIN)/python backend/scripts/licenses.py --check

lint:
	$(BIN)/ruff check --config backend/pyproject.toml backend blender
	cd frontend && npx eslint src

# Regression cases on real footage that is never committed (skipped where it isn't on disk). ~1-2 minutes.
test-local:
	cd backend && CRASHLENS_LOCAL=1 .venv/bin/python -m pytest -q tests/test_local_regression.py

eval:
	cd backend && .venv/bin/python scripts/eval_samples.py --noise 1.5

kitti-download:
	cd backend && .venv/bin/python scripts/kitti_download.py $(ARGS)

eval-real: eval-kitti eval-av2

# KITTI tracking (21 labelled sequences): own speed, other vehicles' position/speed/lane, oracle vs realistic
# calibration, dashcam degradations. ARGS="--seqs 0000,0004 --variants clean" for a subset.
eval-kitti:
	cd backend && .venv/bin/python scripts/eval_real.py --dataset kitti $(ARGS)

av2-download:
	cd backend && .venv/bin/python scripts/av2_download.py $(ARGS)

eval-av2:
	cd backend && .venv/bin/python scripts/eval_real.py --dataset av2 $(ARGS)

# The fault layer under the error measured by eval-kitti: PAIRS=backend/data/eval_real/kitti_<sha>/pairs.json
eval-fault-noise:
	cd backend && .venv/bin/python scripts/eval_fault_noise.py --pairs $(abspath $(PAIRS)) $(ARGS)

# REAL=results/real_kitti_<sha>.json [FAULT=results/fault_noise_<sha>.json]
eval-real-plots:
	cd backend && .venv/bin/python scripts/plot_real.py --real $(abspath $(REAL)) $(if $(FAULT),--fault $(abspath $(FAULT)))

# KITTI raw drives (validation/kitti_drives.json): own speed only, fixed calibration rectangle
eval-kitti-raw:
	cd backend && .venv/bin/python scripts/eval_kitti.py $(ARGS)

eval-obd:
	cd backend && .venv/bin/python scripts/eval_obd.py $(ARGS)

# Own speed vs the dashcam's burned-in GPS speed overlay, on local clips (folder in the gitignored
# validation/overlay_clips.json). Reported as "vs dashcam GPS overlay", separate from KITTI.
eval-overlay:
	cd backend && .venv/bin/python scripts/eval_overlay.py $(ARGS)

eval-sweep:
	cd backend && for n in 1.5 3; do for s in 1 2 3; do .venv/bin/python scripts/eval_samples.py --noise $$n --seed $$s || exit 1; done; done

# make bench [LABEL=baseline] [FLAGS="CRASHLENS_DEVICE=mps ..."] [RUNS=5]
LABEL ?= baseline
RUNS ?= 5
bench:
	cd backend && .venv/bin/python scripts/bench.py --label $(LABEL) --runs $(RUNS) $(FLAGS)

# py-spy flame graph of one full pipeline run. Before/after: `make profile`, then `make profile LABEL=opt FLAGS="..."`.
PROFILE_SVG = results/profile_$(shell git rev-parse --short HEAD)$(if $(LABEL:baseline=),_$(LABEL)).svg
profile:
	mkdir -p results
	@echo "sudo is needed for ONE thing: py-spy reads the Python interpreter's memory from outside the process"
	@echo "(task_for_pid), which macOS only allows as root. Only py-spy runs as root; it starts the benchmark"
	@echo "child (bench.py --child left-turn --runs 1, flags: $(or $(FLAGS),none)) and writes the flame graph."
	@echo "Flame graph SVG: $(CURDIR)/$(PROFILE_SVG)"
	cd backend && sudo .venv/bin/py-spy record --rate 200 --subprocesses -o ../$(PROFILE_SVG) -- \
		env $(FLAGS) .venv/bin/python scripts/bench.py --child left-turn --runs 1

# (d) Core ML export. coremltools 9.0 can't convert YOLO11 under the pinned torch 2.15, so the export runs in a
# separate venv with torch 2.7 (the exported model doesn't need torch to run). Output: backend/models/yolo11s.mlpackage
coreml-export:
	test -d backend/.export-venv || $(PY) -m venv backend/.export-venv
	backend/.export-venv/bin/pip install -q "torch==2.7.0" "torchvision==0.22.0" "ultralytics==8.3.120" "coremltools==9.0" "numpy<2.3"
	cd backend/models && ../.export-venv/bin/python -c "from ultralytics import YOLO; YOLO('yolo11s.pt').export(format='coreml', imgsz=[736, 1280], half=True, nms=False)"

# Every configuration of the optimisation ladder on the current commit, back to back, bracketed by baselines to
# detect drift. Run on AC power with nothing else running. ~35 minutes.
L := CRASHLENS_FRAMES=memory
bench-ladder:
	$(MAKE) bench LABEL=L0-baseline FLAGS=""
	$(MAKE) bench LABEL=La-memframes FLAGS="$(L)"
	$(MAKE) bench LABEL=Lb-cpu FLAGS="$(L) CRASHLENS_DEVICE=cpu"
	$(MAKE) bench LABEL=Lc-batch1 FLAGS="$(L) CRASHLENS_YOLO_BATCH=1"
	$(MAKE) bench LABEL=Lc-batch8 FLAGS="$(L) CRASHLENS_YOLO_BATCH=8"
	$(MAKE) bench LABEL=Ld-coreml-ane FLAGS="$(L) CRASHLENS_COREML=ane"
	$(MAKE) bench LABEL=Le-vecproj FLAGS="$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1"
	$(MAKE) bench LABEL=Lf-ego05 FLAGS="$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5"
	$(MAKE) bench LABEL=Lf-ego075 FLAGS="$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.75"
	$(MAKE) bench LABEL=Lg-pipeline FLAGS="$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_PIPELINE=1"
	$(MAKE) bench LABEL=Lg-pipeline-ego05 FLAGS="$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5 CRASHLENS_PIPELINE=1"
	$(MAKE) bench LABEL=Lz-baseline-end FLAGS=""

# Interleaved version of the ladder (drift-proof speedups): every config once per round, 5 rounds. ~35 minutes.
# Off AC power it stops until you type "yes". Prints a preflight check first (power, thermal, top CPU users, memory) and, at the end, one END-TO-END line:
# baseline -> all-but-d (every optimisation except Core ML, which costs accuracy and isn't default).
# Stalls (a clip run > 2x its median) are counted and shown with the stall-excluded median; every second the top 10
# other processes by CPU and Low Power Mode are logged, and each stall lists the background suspects active during it.
bench-rr:
	cd backend && .venv/bin/python scripts/bench.py --runs 5 --require-ac --preflight --headline all-but-d --round-robin \
		"baseline=" \
		"a-memframes=$(L)" \
		"c-single-pass=$(L) CRASHLENS_YOLO_BATCH=1" \
		"d-coreml-ane=$(L) CRASHLENS_COREML=ane" \
		"e-vecproj=$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1" \
		"f-ego05=$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5" \
		"g-pipeline=$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_PIPELINE=1" \
		"all-but-d=$(L) CRASHLENS_YOLO_BATCH=1 CRASHLENS_VEC_PROJ=1 CRASHLENS_EGO_SCALE=0.5 CRASHLENS_PIPELINE=1"

# Catch the intermittent ~10-25 s stall with py-spy attached (see docs/perf-notes.md). Run on AC power: every stall
# so far was on AC; off AC it stops until you type "yes". Needs sudo for py-spy only (kept fresh during the ~6 min run). RUNS=40 by default.
diagnose-stall:
	backend/scripts/diagnose_stall.sh

# Where does the chain from pixels to verdict break for one case? Re-runs reconstruction with read-only taps and
# writes backend/data/cases/<id>/debug/{debug.mp4, speeds.png, debug.json} (gitignored; case files untouched).
#   make debug-case CASE=<case id>          make debug-sample SAMPLE=left-turn  (with ground truth)
debug-case:
	cd backend && .venv/bin/python scripts/debug_case.py --case $(CASE) $(ARGS)

debug-sample:
	cd backend && .venv/bin/python scripts/debug_case.py --sample $(SAMPLE) $(ARGS)
