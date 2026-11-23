#!/bin/sh
# Catch the intermittent stall in the act (make diagnose-stall). Run on AC POWER: every stall so far was on AC.
#   1. starts diagnose_stall.py (40 pipeline runs in one process, in-process sampler, live "STALL?" flag)
#   2. starts stall_monitor.sh (thermal pressure stream, swap, memory pressure, per-thread CPU, top CPU users)
#   3. attaches `sudo py-spy record --idle` for the whole run (speedscope JSON: open at https://www.speedscope.app)
#   4. on each "STALL?" line, takes `sudo py-spy dump` of the live process (sudo is cached from step 3)
#   5. writes the summary results/stall_<sha>.{json,md}
# sudo is used ONLY for py-spy, which macOS lets read another process's memory only as root.
set -u
cd "$(dirname "$0")/.."
SHA=$(git rev-parse --short HEAD)
RUNS=${RUNS:-40}
RAW=$(mktemp -d)/stall_raw
OUT=../results/stall_${SHA}
echo "sudo will be asked for once, for py-spy only. Outputs: ${OUT}.{md,json,speedscope.json}, ${OUT}_dump.txt, ${OUT}_monitor.log"
sudo -v || exit 1
.venv/bin/python scripts/diagnose_stall.py --runs "$RUNS" --pause 3 --out "$RAW" > "$RAW.log" 2>&1 &
PY=$!
sleep 1
scripts/stall_monitor.sh "$PY" "${OUT}_monitor.log" &
sudo .venv/bin/py-spy record --pid "$PY" --idle --rate 100 --format speedscope -o "${OUT}.speedscope.json" > /dev/null 2>&1 &
( tail -f "$RAW.log" & TP=$!; while kill -0 "$PY" 2>/dev/null; do sleep 1; done; kill $TP ) | while read -r line; do
  echo "$line"
  case "$line" in
    STALL*) { echo "=== $(date '+%H:%M:%S') $line"; sudo -n .venv/bin/py-spy dump --pid "$PY" --locals 2>&1; } >> "${OUT}_dump.txt" ;;
  esac
done
wait "$PY"
sleep 2
.venv/bin/python scripts/diagnose_stall.py --summarize "$RAW.json" \
  --note "power: $(pmset -g batt | head -1 | sed "s/.*'\(.*\)'.*/\1/")" --note "py-spy: ${OUT}.speedscope.json" >/dev/null
sudo chown "$(id -un)" "${OUT}.speedscope.json" 2>/dev/null
echo "done: ${OUT}.md"
