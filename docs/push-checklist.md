# Pre-push checklist

Audit run 2026-12-10 (Apple M5, 24 GB, macOS 26.6.2). History checks on `cb6d79d`, 130 commits, all refs. Fresh-clone
checks on `7f0db58`. Nothing has been pushed.

| # | Check | Result | Status |
|---|---|---|---|
| 1 | Secret scan, full history | `gitleaks git --log-opts=--all` (gitleaks 8.30.1): 130 commits, no leaks. Working tree (`gitleaks dir .`): no leaks | pass |
| 2 | Personal data in history | Every commit's author and committer is the owner's personal Gmail address. Public history exposes it; changing it means rewriting history (owner's decision; not done). No tracked file contains the local home path or that email | **decision needed** |
| 3 | Footage, photos, documents, case data | Media ever committed: `samples/{left-turn,red-light,rear-end}/dashcam.mp4` (synthetic Blender renders, see samples/README.md), 3D models (Kenney CC0, own Blender exports), result plots. Never committed: `backend/data/`, case folders, evidence uploads, `carcrash1.mp4`, `dashcam-rear-end.mp4` (ignored). Evidence test fixtures are generated in code and marked SAMPLE. `CrashLensPlan.pdf` (the project spec) is tracked: owner to confirm it should be public | pass; spec PDF needs owner's OK |
| 4 | .gitignore coverage | Covers `backend/data/` (cases, evidence uploads, SQLite), raw profiling output (`*.speedscope.json`, `*_monitor.log`), raw stall JSON (`stall_*.json`, `*_procs.json`), `validation/overlay_clips.json`, OBD logs, `backend/models/` (YOLO weights, downloaded on first use: checked in the fresh clone), the portfolio-plan PDF. Exception: `results/stall_32f3466.json` was committed (f4e407f, 2026-11-23) before the ignore rule and is still tracked; it holds no process names (no name/process/command fields) | pass; owner to decide whether to untrack it |
| 5 | CI skips local-footage tests | `tests/test_local_regression.py` needs `CRASHLENS_LOCAL=1` and the footage on disk; without either, all 4 tests skip ("local footage regression (make test-local)"). Checked locally without the variable and in the fresh clone with `make test-local` (4 skipped). CI also runs ruff and eslint now (7f0db58) | pass |
| 6 | Repo size | `.git`: 17.1 MiB packed + 12.8 MiB loose; tracked files 18.0 MB. Largest blobs in history: the three sample clips, two versions each, 2.36-2.79 MB; then `CrashLensPlan.pdf` 0.64 MB, the three project glTF models ~0.45 MB each, `kenney/delivery.glb` 0.23 MB, `package-lock.json` 0.21 MB. Nothing over 3 MB | pass |
| 7 | README links | 7 relative links and 16 code paths: all exist, except `validation/obd_manifest.json`, which the README tells the user to create from the tracked `obd_manifest.example.json` (gitignored on purpose), and a `(link)` placeholder inside an HTML comment (not rendered). No external URLs besides localhost | pass |
| 8 | npm dependencies | `npm ci` reports 6 advisories (1 low, 1 moderate, 1 high, 3 critical), all in dev/build tools: vitest, @vitest/mocker, tinypool, cross-spawn, minimatch, postcss. Runtime packages (react, three, drei, fiber, zustand) are not affected. Fixes exist but upgrade the test toolchain (vitest); not applied under the feature freeze | **decision needed** |

## Fresh clone (`git clone` of the local repo into a new temp folder, at 7f0db58)

| Step | Time | Result |
|---|---|---|
| `make setup` | 27.4 s | exit 0. pip and npm used this machine's caches, so a first-ever setup downloads torch and the node modules and takes much longer (not measured). npm notes that esbuild's and fsevents' install scripts aren't in `allowScripts`; the build and tests work regardless |
| `make test` | 64.6 s | 280 backend passed, 4 skipped (local footage); 95 frontend passed |
| `make lint` | 1.4 s | ruff: all checks passed; eslint: no problems |
| `make eval` | 35.4 s | downloaded `yolo11s.pt` into `backend/models/` (gitignored); 3/3 correct, 0 wrong driver; result file identical to `d0f7b0b`'s (timing and provenance fields aside), so the lint changes didn't change behaviour |
| `make test-local` | <1 s | 4 skipped (no footage) |
| `make demo` | not run as is | ports 8000 and 5173 were held by the owner's running dev servers, and the Vite proxy is fixed to 8000. Checked instead: the demo API from the clone (`CRASHLENS_INCLUDE_FIXTURES=1` uvicorn on port 8011) serves `/health`, lists `demo-left-turn`, returns its verdict (B 91 %: left_turn_yield on B, unsafe_speed on A) and `/docs` (200); `npx vite build` succeeds (2.1 s). Run `make demo` once with the dev servers stopped |

## Make targets that need something a fresh clone doesn't have

`eval-kitti-raw` / `eval-kitti` (need `make kitti-download ARGS=--accept-license`, plus `--tracking` for eval-kitti), `eval-obd` (your drives),
`eval-overlay` (local clips in `validation/overlay_clips.json`), `debug-case` / `diagnose-stall` (a case or bench run),
`coreml-export` (separate venv, macOS), `profile` (sudo), `bench`, `bench-rr`, `bench-ladder` (run by the owner).

## Decisions before pushing

1. Commit identity: publish with the personal Gmail address on all 130 commits, or rewrite history to another
   address (for example a GitHub noreply address).
2. `CrashLensPlan.pdf`: keep it public or not.
3. `results/stall_32f3466.json`: keep or untrack.
4. npm dev-tool advisories: upgrade vitest/postcss now, or after publishing.
5. LICENSE: done, AGPL-3.0 (2026-12-24). Team section: Evan's line in README "Team and contributions" is still a placeholder.
