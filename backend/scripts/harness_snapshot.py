"""The noise harness's 153 published rows (144 scenario × level rows plus the 9 "all" rows) as a committed snapshot.

  python scripts/harness_snapshot.py --check results/fault_noise_<sha>.json    exit 1 and list rows that changed
  python scripts/harness_snapshot.py --update results/fault_noise_<sha>.json   rewrite the snapshot (a deliberate,
                                                                                reviewed change: say why in the commit)
Each row: trials, correct, correct_low, abstained, wrong_driver, wrong_driver_low, right_driver_wrong_rule(+_low).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SNAPSHOT = ROOT / "backend" / "tests" / "snapshots" / "fault_noise_rows.json"
FIELDS = ("trials", "correct", "correct_low", "abstained", "wrong_driver", "wrong_driver_low",
          "right_driver_wrong_rule", "right_driver_wrong_rule_low")  # fmt: skip


def snapshot_rows(run: dict) -> dict[str, list[int]]:
    rows = {f"{r['sample']}|{r['model']}|{r['scale']:g}": [r[f] for f in FIELDS] for r in run["rows"]}
    rows.update({f"all|{s['model']}|{s['scale']:g}": [s[f] for f in FIELDS] for s in run["summary"]
                 if s["group"] == "all"})  # fmt: skip
    return dict(sorted(rows.items()))


def diff(new: dict, old: dict) -> list[str]:
    out = []
    for k in sorted(set(new) | set(old)):
        if new.get(k) != old.get(k):
            a, b = old.get(k), new.get(k)
            what = ", ".join(f"{f} {x} -> {y}" for f, x, y in zip(FIELDS, a or [None] * 8, b or [None] * 8) if x != y)
            out.append(f"{k}: {what.replace('wrong_driver', 'wrong')}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", type=Path)
    g.add_argument("--update", type=Path)
    g.add_argument("--check-head", action="store_true", help="check results/fault_noise_<HEAD sha>[-dirty].json")
    a = ap.parse_args()
    if a.check_head:
        import subprocess

        sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, check=True).stdout.strip()  # fmt: skip
        found = sorted((ROOT / "results").glob(f"fault_noise_{sha}*.json"))
        if not found:
            sys.exit(f"no results/fault_noise_{sha}*.json: run the harness first")
        a.check = found[-1]
    path = a.check or a.update
    rows = snapshot_rows(json.loads(path.read_text()))
    if a.update:
        source = path.resolve().relative_to(ROOT).as_posix()
        SNAPSHOT.write_text(json.dumps({"source": source, "rows": rows}, indent=1) + "\n")
        print(f"snapshot updated from {source}: {len(rows)} rows")
        return
    changed = diff(rows, json.loads(SNAPSHOT.read_text())["rows"])
    for line in changed:
        print(line)
    print(f"{len(changed)} of {len(rows)} rows differ from the snapshot" if changed else f"all {len(rows)} rows match")
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    main()
