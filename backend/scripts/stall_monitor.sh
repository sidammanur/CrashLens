#!/bin/sh
# System-side monitor for scripts/diagnose_stall.py: once a second, log swap, page-outs, memory pressure,
# per-thread CPU of the target PID and the top CPU users; plus a live stream of macOS thermal-pressure level
# changes ("mTPL = N" from thermalmonitord), which `pmset -g therm` does not show.
# Usage: stall_monitor.sh <pid> <logfile>
pid=$1; log=$2
/usr/bin/log stream --style compact --predicate 'process == "thermalmonitord" AND eventMessage BEGINSWITH "mTPL"' \
  2>/dev/null | sed -u 's/^/thermal-pressure: /' >> "$log" &
LS=$!
trap 'kill $LS 2>/dev/null; pkill -P $$ 2>/dev/null' EXIT
while kill -0 "$pid" 2>/dev/null; do
  {
    echo "=== $(python3 -c 'import time;print(f"{time.time():.3f}")')"
    pmset -g therm | grep -v '^Note' | sed 's/^/therm: /'
    sysctl -n vm.swapusage | sed 's/^/swap: /'
    vm_stat | grep -E 'Pageouts|Swapouts|Pages free|Compressor' | sed 's/^/vm: /'
    memory_pressure -Q 2>/dev/null | tail -1 | sed 's/^/mp: /'
    ps -o %cpu=,rss= -p "$pid" | sed 's/^/proc: /'
    ps -M -p "$pid" | awk 'NR>1 && $4+0 > 5 {print "thread: " $0}'
    ps -Ao pcpu=,pid=,comm= -r | head -5 | sed "s|^|top: |"
  } >> "$log" 2>&1
  sleep 1
done
