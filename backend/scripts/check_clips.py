"""Check a static site build before it is published (standard library only, so the Pages deploy can run it).

A video file in the build must be either a synthetic sample's footage (`samples/<slug>/footage.mp4` with that slug
listed as synthetic in the build's `samples/index.json`) or a real clip cleared by name in
`backend/scripts/cleared_clips.json`. Anything else is a problem, and the command exits 1.

  python backend/scripts/check_clips.py frontend/dist
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

VIDEO = (".mp4", ".mov", ".m4v", ".webm")
ALLOWLIST = Path(__file__).resolve().parent / "cleared_clips.json"


def build_problems(dist: Path, allowlist: Path = ALLOWLIST) -> list[str]:
    cleared = set(json.loads(allowlist.read_text()).get("cleared", []))
    index = dist / "samples" / "index.json"
    synthetic = {s["slug"] for s in json.loads(index.read_text())["samples"] if s.get("kind") == "synthetic"} \
        if index.is_file() else set()
    problems = []
    for p in sorted(dist.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in VIDEO:
            continue
        rel = p.relative_to(dist)
        is_synthetic = len(rel.parts) == 3 and rel.parts[0] == "samples" and rel.parts[1] in synthetic \
            and rel.name == "footage.mp4"
        if not is_synthetic and p.name not in cleared:
            problems.append(f"{rel}: not a synthetic sample's footage and not cleared in {allowlist.name}")
    return problems


def main() -> None:
    dist = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("frontend/dist")
    problems = build_problems(dist)
    for p in problems:
        print(p)
    print(f"{len(problems)} video file(s) not allowed in the build" if problems else "build videos: all allowed")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
