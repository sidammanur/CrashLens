"""The noise harness's 153 rows are pinned to a committed snapshot (tests/snapshots/fault_noise_rows.json): every
change to the published wrong-driver figures has to be a deliberate, reviewed snapshot update
(`scripts/harness_snapshot.py --update`), and the published results file, the README and resume-numbers.md must cite
the same run. `make check-harness` re-runs the harness against it (about 6 minutes; needs the local KITTI/AV2 pairs)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "scripts"))

import harness_snapshot as hs  # noqa: E402

SNAP = json.loads(hs.SNAPSHOT.read_text())


def test_the_snapshot_has_all_153_rows_and_equals_the_published_run():
    assert len(SNAP["rows"]) == 153
    published = json.loads((ROOT / SNAP["source"]).read_text())
    assert hs.snapshot_rows(published) == SNAP["rows"]


def test_the_readme_and_resume_numbers_cite_the_snapshotted_run():
    name = Path(SNAP["source"]).stem  # fault_noise_<sha>
    for doc in ("README.md", "docs/resume-numbers.md"):
        assert name in (ROOT / doc).read_text(), doc


def test_check_lists_changed_rows(tmp_path):
    run = json.loads((ROOT / SNAP["source"]).read_text())
    run["rows"][0]["wrong_driver"] += 1
    changed = hs.diff(hs.snapshot_rows(run), SNAP["rows"])
    assert len(changed) == 1 and "wrong" in changed[0]
