# Pre-push checklist

Audit run 2026-12-10 on `cb6d79d` (130 commits, all refs). Nothing has been pushed.

| # | Check | Result | Status |
|---|---|---|---|
| 1 | Secret scan, full history | `gitleaks git --log-opts=--all` (gitleaks 8.30.1): 130 commits, no leaks. Working tree (`gitleaks dir .`): no leaks | pass |
| 2 | Personal data in history | Every commit's author and committer is the owner's personal Gmail address. Public history exposes it; changing it means rewriting history (owner's decision; not done). No tracked file contains the local home path or that email | **decision needed** |
| 3 | Footage, photos, documents, case data | Media ever committed: `samples/{left-turn,red-light,rear-end}/dashcam.mp4` (synthetic Blender renders, see samples/README.md), 3D models (Kenney CC0, own Blender exports), result plots. Never committed: `backend/data/`, case folders, evidence uploads, `carcrash1.mp4`, `dashcam-rear-end.mp4` (ignored). `CrashLensPlan.pdf` (the project spec) is tracked: owner to confirm it should be public | pass; spec PDF needs owner's OK |
| 4 | .gitignore coverage | Covers `backend/data/` (cases, evidence uploads, SQLite), raw profiling output (`*.speedscope.json`, `*_monitor.log`), raw stall JSON (`stall_*.json`, `*_procs.json`), `validation/overlay_clips.json`, OBD logs, the portfolio-plan PDF. Exception: `results/stall_32f3466.json` was committed (f4e407f, 2026-11-23) before the ignore rule and is still tracked; it holds no process names (checked: no name/process/command fields) | pass; owner to decide whether to untrack it |
| 5 | CI skips local-footage tests | not yet checked | **pending** |
| 6 | Repo size, largest files in history | not yet measured | **pending** |
| 7 | README links and make targets from a fresh clone | not yet run (clone, make setup, make demo, make test) | **pending** |
