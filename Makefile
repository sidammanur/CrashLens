# CrashLens: one-command setup, demo, tests and evaluation.
#   make setup   install backend (Python 3.11) and frontend dependencies
#   make demo    run the app with the cached demo case (no GPU, no video processing, no API key)
#   make dev     run the app for real uploads
#   make test    backend + frontend tests
#   make eval    end-to-end accuracy against the rendered ground-truth samples (results/ with the git SHA)
#   make kitti-download / eval-kitti / eval-obd   real-world own-speed validation (see README, Validation)

PY ?= python3.11
VENV := backend/.venv
BIN := $(VENV)/bin

.PHONY: setup demo dev test eval eval-sweep bench profile eval-kitti eval-obd kitti-download

setup:
	test -d $(VENV) || $(PY) -m venv $(VENV)
	$(BIN)/pip install -q -r backend/requirements.txt
	cd frontend && npm ci

demo:
	@echo "Open http://localhost:5173 and pick the demo case under 'Earlier cases'."
	CRASHLENS_INCLUDE_FIXTURES=1 $(BIN)/uvicorn crashlens.api:app --app-dir backend --port 8000 & \
	cd frontend && npx vite --port 5173; kill %1

dev:
	$(BIN)/uvicorn crashlens.api:app --app-dir backend --reload --port 8000 & \
	cd frontend && npx vite --port 5173; kill %1

test:
	cd backend && .venv/bin/python -m pytest -q
	cd frontend && npx vitest run

eval:
	cd backend && .venv/bin/python scripts/eval_samples.py --noise 1.5

kitti-download:
	cd backend && .venv/bin/python scripts/kitti_download.py $(ARGS)

eval-kitti:
	cd backend && .venv/bin/python scripts/eval_kitti.py $(ARGS)

eval-obd:
	cd backend && .venv/bin/python scripts/eval_obd.py $(ARGS)

eval-sweep:
	cd backend && for n in 1.5 3; do for s in 1 2 3; do .venv/bin/python scripts/eval_samples.py --noise $$n --seed $$s || exit 1; done; done

# make bench [LABEL=baseline] [FLAGS="CRASHLENS_DEVICE=mps ..."] [RUNS=5]
LABEL ?= baseline
RUNS ?= 5
bench:
	cd backend && .venv/bin/python scripts/bench.py --label $(LABEL) --runs $(RUNS) $(FLAGS)

# py-spy flame graph of one full pipeline run (macOS needs sudo for py-spy to sample a process)
profile:
	mkdir -p results
	cd backend && sudo .venv/bin/py-spy record --rate 200 --subprocesses -o ../results/profile_$$(git rev-parse --short HEAD)$(if $(LABEL:baseline=),_$(LABEL)).svg -- \
		env $(FLAGS) .venv/bin/python scripts/bench.py --child left-turn --runs 1
