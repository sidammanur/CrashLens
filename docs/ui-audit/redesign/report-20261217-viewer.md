# Round report, 2026-12-17: the sample viewer, landing rebuild, results viewer

Branch `overhaul/3d-replay`, nothing pushed. Commits this round: `52975b0` (lanes), `a700cfc` (evidence step),
`b03fc3d` (Lighthouse fixes), `62c71e0` (viewer checkpoint), `2deb888` (landing, results viewer), and the final commit
with this file.

## Your decisions after the checkpoint

1. **carcrash1, B = box 2 (track 40).** Case `7aea6d3700ba` was backed up to `~/CrashLens-backups/real-rerun-20261217/`
   and re-run in place on the current pipeline, with your saved impact (10.067 s) and calibration, and B tapped at the
   centre of track 40's box on frame 50. The log is `rerun.log` in the same folder. Result: B 100 % at normal
   confidence (range 100–100), with two rules: Ran a red light (§ 544.007) and Failed to yield on a left turn
   (§ 545.152). It's listed locally as the real sample "Left turn at a signal".
2. **Pexels:** prepared, but the clips aren't here yet.
   - **Built:** the leak check now also fails on anything named after a configured local sample that isn't derived
     JSON (frames, posters, thumbnails), in git or in a build, alongside the existing check by name or content for
     the video itself. The viewer supports a public real-footage sample with `footage: false` and
     `demo: "measurement"`: Reconstruction mode only, no verdict, the caption "Measurement demo: no crash. Shows
     speeds, lanes and vehicles CrashLens measures from real footage.", and "Video by <creator> on Pexels · Watch
     the original on Pexels ↗". In the public build it shows in the Real group instead of the local-only note.
   - **Still to do once you add the clips and give me their IDs and creators:**
     - A no-crash "measurement" run: the pipeline currently needs an impact time and always judges.
     - Face and plate blurring for any frame we display. The detector (COCO) finds neither faces nor plates, so this
       needs a choice of model. I'll propose one with its licence before adding it.
     - The derived-data export.
3. **Rear-end real sample (`630ff1d776d7`):** backed up, then re-run in place on the current pipeline with your saved
   impact (8.207 s) and calibration: 5 facts, insufficient evidence (unchanged).
4. **Deletions:**
   - The 22 true duplicate eval files are gone.
   - **Correction:** 3 of the 25 I'd listed (`eval_synthetic_noise0_seed1_b03fc3d.*`, the exact-clicks run) had no
     committed counterpart. I moved them to `~/CrashLens-backups/eval-noise0-20261217/` instead of deleting them.
   - The old landing components (`HeroMedia`, `HeroTrace`, `DemoReplay`, `DemoRules`, `DemoDispute`) and
     `public/landing/samples/` are removed.
   - Now unused but kept for you to decide: `backend/scripts/landing_media.py` (it generated those files) and
     `frontend/src/components/SourceVideo.tsx` (the results page uses the new viewer; one copy test still reads it).
5. **Hero:**
   - **Layout:** left-aligned split, with the headline (on one line at 1440), subline and buttons on the left. The
     mono line "VALIDATED ON KITTI · ARGOVERSE 2 →" links to the validation band, and one quiet line of text sits
     under the viewer.
   - **The viewer:** sits on the right and is taller than wide on desktop. A dashcam frame is 16:9, so portrait
     stacks two 16:9 panes (9:8 overall): Compare puts the footage over the reconstruction, and Footage puts the
     readings under the footage. Reconstruction and Truth fill the frame. The draggable side-by-side split lives on
     `?page=samples` and the results page, where the panel is wide.
   - **Screenshots:** `docs/ui-audit/redesign/full/v7-hero-1440.png` and `v7-hero-390.png` (local, gitignored).
6. **Synthetic captions:** kept on the ±1.5 px configuration.

## The rest of the landing (in order)

1. Header.
2. Split hero.
3. How it works (`#how-it-works`): Inputs → Reconstruction (Rules engine, Uncertainty) → graphite Outputs, with thin
   connectors that pulse only under normal motion.
4. Validation band.
5. What it checks: rows 01–04. The panel is the active rule's sample in a bare viewer in Reconstruction mode, looping
   (never under reduced motion) and mounted only when it nears the viewport. Lane changes has no reconstructed
   sample, so it shows its render labelled "rendered still · no reconstructed sample yet".
6. Why CrashLens: four numbered cards.
7. Limits and FAQ (`#faq`): one "Know the limits" row, then the six questions.
8. Closing panel and footer.

## Results page

The replay is `CaseReplay`, with the same frosted control (Footage · Reconstruction · Compare) and the same Compare
split (`SplitFrame`, shared with the sample viewer). It runs on the page's own clock, so the timeline and every "jump
to this moment" drive it. Compare and Footage look from A's seat. The camera tabs sit under the frame in
Reconstruction. Bundled demo cases with no footage show the reconstruction only. A synthetic `sample-*` case shows its
rendered clip.

## Fixed along the way

- **Separate clocks per viewer:** the replay clock was a single global store, so two viewers on the landing would
  have driven each other. Each viewer now has its own clock, and there's a test for it.
- **Shader failure:** drei's SoftShadows patches three.js's shared shader code. A second canvas patched it again and
  the shaders failed to compile (found by the e2e test's console guard). Now one mounted canvas owns it at a time.
- **Build type error:** `tsc -b`, which CI runs, failed on `useReplay()` without a selector after the store change.
  Fixed, and `make build` now runs `tsc -b` + vite + the leak check.
- **Results contrast:** the trail legend's text was invisible on the light page background (contrast 1.07). It has a
  light-background variant now.
- **Square corners:** the validation band's corners were square because `rounded-3xl` isn't in this project's radius
  scale.

## Checks

| Check | Result |
|---|---|
| `make test` | exit 0: 417 backend (5 skipped), 259 frontend |
| `make e2e` | 4 flows pass: sample case, sample viewer (hero, Compare drag, modes, switching, Real note, full case), your own case's evidence, your own video through the evidence step |
| `make build` + leak check | passes; "local-only clips: none in git or the build" |
| Lighthouse desktop, production build | landing 98 / 100 / 100 / 100, results 98 / 100 / 100 / 100 (Performance / Accessibility / Best practices / SEO), two runs each. Landing CLS 0.024 (the picker loading), TBT 0 ms. |
| Responsive | no sideways scroll at 390 (emulated) or 1440 |
| Reduced motion | no autoplay, no loop, no pulse, no reveal animation |
| Third-party assets | none added: samples are our renders, and fonts and models are bundled |
| Screenshots (committed) | `docs/ui-audit/redesign/after-20261217-viewer/`, 6 JPEGs, 2.6 MB, taken on an empty data folder (no real clip or title can appear). "Before" is the committed `before-after-20261217-c/after/` set. |
| `make eval` | wrong driver 0/3; identical to the committed `1c85db0` run apart from provenance |

## Open items for you

- The Pexels clip IDs and creators, then the measurement-only run, a blur model choice, and the derived export.
- Whether to delete `landing_media.py` and `SourceVideo.tsx`.
- The real samples' pick chips show your clips' titles locally ("Rear-end on a multi-lane road", "Left turn at a
  signal"). These never reach a build, because the titles come from the gitignored config.

Deleted in 67e81c6.
