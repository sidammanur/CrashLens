#!/usr/bin/env bash
# The API for the end-to-end test: a fresh temporary data folder, the bundled samples enabled, and one writable copy
# of the left-turn sample as an ordinary case ("e2e-left-turn") so evidence can be added and exported (the bundled
# samples are read-only). Nothing touches backend/data.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="$(mktemp -d)"
mkdir -p "$DATA/cases"
cp -R "$ROOT/backend/fixtures/demo-left-turn" "$DATA/cases/e2e-left-turn"
python3 - "$DATA/cases/e2e-left-turn/case.json" <<'PY'
import json, sys
p = sys.argv[1]; m = json.load(open(p)); m.update(case_id="e2e-left-turn", sample=False)
json.dump(m, open(p, "w"))
# an analysed case of your own has its pipeline progress: done
json.dump({"stage": "done", "percent": 100.0, "message": "Done", "updated_at": "2026-12-17T00:00:00Z"}, open(p.replace("case.json", "status.json"), "w"))
PY
cd "$ROOT"
CRASHLENS_INCLUDE_FIXTURES=1 CRASHLENS_DATA_DIR="$DATA" exec backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --port 8013
