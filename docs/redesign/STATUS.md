# Redesign status

## CURRENT RUN: build the new design (2026-12-23), from `docs/redesign/kit/MASTER_PROMPT.md`

The mockup (`docs/redesign/kit/mockup/`) replaces BRIEF.md for anything visual. Stay on `redesign/road`, PR #4, no merge.
STOP cases: pipeline/fact/rule/threshold/scoring change needed; lane-change fix needs pipeline code; CI samples shows a
verdict, caption, fired rule or driver difference.

Plan and progress (tick as done):
- [x] P1.1 SyncedVideo re-seek on loadedmetadata + e2e sync test (4 samples, Compare, paused/scrub/replay, 0.1 s)
- [x] P1.2 ship exact-click (--noise 0) runs as the samples, "Lane corners placed exactly"; hero agrees with left-turn
- [x] P1.3 samples with B > 1 m off leave the site; lane change 4.3 m: find why, report, STOP before pipeline code
- [ ] P1.4 CI samples job: first differing frame Linux vs Mac; pin or loosen only that numeric check, with numbers
- [STOPPED] P1.4: see docs/redesign/ci-samples-investigation.md (decoder mismatch; lane-change abstain note differs on Linux).
  Earlier: CI diagnostic pushed (c7f2c10: decoded-frame fingerprints + fresh-run case files as artifact
  `sample-check`). Local facts: MPS vs CPU identical; system ffmpeg on PATH changes nothing; local OpenCV decodes with
  its bundled FFmpeg (avcodec 61.19.100). Mac fingerprint: scratch fp-mac.json (regenerate: scripts/decode_fingerprint.py).
  Next: download the artifact, find the first differing frame, then pin or loosen.
- Samples now: exact clicks; on site only left-turn (B 0.74 m); red-light 1.26, rear-end 1.40, lane-change 5.19 off.
- Landing build approach: port the mockup's JS (docs/redesign/kit/mockup/website.html: FR frames, D per-frame hero
  positions [ax,ay,bx,by,bHeading,aMph,bMph], BX B boxes, TR wrong-driver rows) into React, with a script generating
  that data from real sources into frontend/public/landing/.
- [~] P2 tokens: src/theme/tokens.json + tailwind.config.js done; old color classes codemodded (60 files);
  index.css typography still to rewrite (t-display/t-title/t-body/t-small/t-label/t-value, focus-ring). (dark page, Source Serif 4 / Geist / Geist Mono, one tokens file), no slate/amber/teal/road colors
- [~] P3 public site: components/site/Website.tsx + WebsiteView.tsx (converted from the mockup), data from lib/landing.ts;
  landing drawn at 1440 and 390 like the mockup. Still: Samples/How it works/Credits restyle, 3D scene darkened, scroll rail check.
- [ ] P3 (rest) (SVG hero, no three.js on landing), Samples/How it works/Credits restyle
- [ ] P4 local app plan (components/local/): LocalShell (logo, Samples/GitHub on home, "Start over" in the flow) +
  StepBar (5 steps Clip, Moment, Lane, Other car, Result: a lane line, solid behind the car, dashed ahead; finished
  steps clickable); LocalHome (Drop a clip here, Your clips, No clip? Use one of these from data); Clip (3 questions,
  More details closed, Start, progress on the lane line); Moment and Lane/Other car in the mockup's video-left,
  panel-right layout; While it works (car along the lane, tied to the real percent, one line per stage, evidence
  line); Result (headline by outcome, range, footage beside 3D replay, reason, four numbers, three closed sections);
  backend-down message. make demo -> the exact-click left-turn run.
- [~] P4 progress: lib/steps.ts (5 steps), components/local/{StepBar,LocalHeader,LocalHome}.tsx, lib/headline.ts
  (+tests), lib/myCases.ts names; App.tsx: localhost opens on LocalHome, cases wrapped in LocalHeader + StepBar
  (finished steps clickable), blocking evidence step removed, ProcessingScreen rewritten (stage line, percent,
  evidence line). Still to do: Moment (ConfirmImpactScreen) and Lane/Other car (CalibrationScreen) in the mockup's
  video-left/panel-right layout with "That's it" / "Is this the other car?" Yes / Pick another / "Work it out";
  Result page top (headline, range, footage beside 3D replay, reason with Show me / That's wrong, four numbers,
  closed: Add evidence, Every rule it checked, Fix something); backend-down message; make demo; tests; e2e.
- [x] P4 Moment: ConfirmImpactScreen in the mockup layout (video + "Time in the clip" lane slider, other candidates as
  small frames, thumbnail strip only for long videos, crop/full-recording and road-view tools only when needed,
  "Is this when they hit?" / "Find the moment they hit", "That's it" confirms the frame showing).
- [x] P4 Lane / Other car: CalibrationScreen panel from the mockup (Mark your lane, one instruction that changes with
  what's left and says when a corner is off the paint, The lines are: Dashed / Solid, everything else under More,
  a 2x zoomed view while dragging, Next, the other car; Is this the other car? Yes / Pick another, then its type;
  Work it out stays off until the car is confirmed).
- [x] P4 Result: headline by outcome (lib/headline.ts) with the range and "Not legal advice" beside it, or "No verdict"
  with the samples export's reason; the replay; the reason (rule, explanation, statute) with Show me / That's wrong;
  four numbers from facts and tracks (lib/keyNumbers.ts; B at the turn is 14 mph, the mockup said 13: the data wins);
  closed: Add evidence, Every rule it checked (split, rule cards, every diagnostic, speeds, facts, disputes,
  corrections, disclaimer), Fix something (recon quality, road type, lanes, car types, render, SHA-256).
  Replay: opens Side by side (footage beside the 3D from above) on one timeline; Footage, Reconstruction and Compare
  are in Options. The 3D scene uses a new 'dark' tone (Road.tsx, ReplayCanvas.tsx) from the hero's colours.
- [x] P4 make demo opens the left-turn sample's exact-click result (/?case=sample-left-turn; a fresh visit may open a
  public sample, never a private case). demo-left-turn stays as a backend test fixture only. Backend-down line done.
- [ ] P4 local app: drop screen, 5 steps (Clip, Moment, Lane, Other car, Result), result page layout
- [ ] P5 words: mockup copy, copy.md, README < 600 words with `<!-- Sid: why I built it -->`
- [ ] P6 real-browser checks, fresh clone, Lighthouse, recordings in ~/CrashLens-backups/redesign-final-<date>/


Brief: `docs/redesign/BRIEF.md`. Branch: `redesign/road`, cut from `origin/main` at `61c02b2`. Nothing pushed.

## Done

- **Phase 0 checks** (2026-12-22): branches, deploy, skills and agents, all below.
- `BRIEF.md` saved.
- **Answers to Phase 0** (2026-12-23):
  - Hero: precompute it. The viewer's controls don't count toward the 18; at most 6 at once, the rest in one menu.
  - carcrash1: B is box 2.
  - The blader humanizer was moved to `~/CrashLens-backups/blader-humanizer-20261223/`; only `the-humanizer` is used.
  - The rest of section 0 blocks only Phase 3 and publishing the clips.
- **Deploy clip check** (`6fbeeb0`): `scripts/check_clips.py` runs in `pages.yml` before the existing Leak gate.
  Videos must be synthetic sample footage or named in `scripts/cleared_clips.json` (empty). Correction to Phase 0:
  `pages.yml` already had a Leak gate (from PR #3); it bans the real clips' names outright, so clearing a clip means
  editing that line too.
- **Hero data** (`fae5641`):
  - Fixture `backend/fixtures/hero-left-turn`: the left-turn run with exact clicks, which has the turning-left and
    gap facts (gap 1.54 s ± 0.28).
  - `scripts/hero_gap_sweep.py` writes `frontend/public/landing/hero/gap-sweep.json`: 57 steps. § 545.152 applies
    at 0.5-3.4 s (B 100 %, range B 80-100 %, normal confidence); from 3.5 s the verdict is insufficient evidence.
  - `tests/test_hero_gap_sweep.py` regenerates it.
  - Brief section 5 corrected.

## Phase 1 progress (2026-12-23)

- Commit `4406f60`:
  - road tokens (Overpass and Overpass Mono, palette, 4 px radius, six text styles in `index.css` as `road-*`);
  - car B darkened to `#BF3F19` to pass AA, enforced by `lib/roadColors.test.ts`;
  - the landing hero (`components/road/RoadHero.tsx`, `HeroStage.tsx`) with `lib/verdictSentence.ts`,
    `lib/shiftAlong.ts` and the lane-line scrubber (`components/road/LaneScrubber.tsx`, `lib/laneDashes.ts`).
- Results top:
  - the verdict as a sentence (`components/road/RoadVerdict.tsx`), with the split bar, speeds and disclaimer in one
    closed section;
  - the viewer's controls: modes, play, the lane-line scrubber, and an Options menu (speed, camera, legend). The old
    Timeline row is gone from the results page; the component is kept.
- Commit `8609307`, design-critic round 1 (REVISE: put the results chrome on the road system). Done: the header
  (Samples, How it works, GitHub, one outlined button); the case title as one context line under a single h1; solid
  asphalt mode tabs; sentence-case light states; a 4 px frame; a square split handle; one speed readout in Compare;
  the `#F3F4F4` page; the stage above the slider on phones. Removed one more thing: the "02" heading above the
  viewer.
- Round 2 (REVISE: no signal chip until a light is seen). Done: `lib/signals.ts` `seenHudSignals`, with its own
  test; the overlay box draws only when there are rows; the scrubber's impact tick is white, not car B's colour.
  Hero camera reframed so car A stays in view up to 3.4 s.
- `.claude/agents/design-critic.md` created as written. It loads at the next session start, so both rounds ran
  its exact text in a general-purpose agent limited to Read and Glob.
- Deliverables: `~/CrashLens-backups/redesign-phase1-20261223/` (four full-page screenshots and `hero-drag.mp4`,
  10 s). They are not committed.
- Counts (1440, header and hero): 63 words, 8 controls, 6 text styles. The whole landing is still 7,709 px, 760
  words and 48 controls, because the old sections below the hero are Phase 2.
- **Not done, open for Phase 2:**
  - critic points left: the 3D ground is pale, not asphalt (the shared renderer); the header and hero buttons both
    say "Analyze a video" locally; the "Measured" label; the SHA and Received line (kept: it is the evidence
    record, so removing it is Sid's call); the lane line reads as a progress bar at 390;
  - `frontend-developer` and `Code Reviewer` from subagents.cc are not installed; Phase 1 didn't use them;
  - `make eval` not run yet (at the end of the redesign).

## Phase 1 review fixes (2026-12-23)

- **Results** (`5b81028`):
  - inferred facts say "inferred" everywhere: the fact sentence, the facts table and the rule evidence, each naming
    the light they came from. All four inferred facts (B's light in demo-red-light, sample-left-turn,
    hero-left-turn and sample-red-light) are the same kind;
  - the low-confidence line no longer mentions oncoming traffic: B is cross traffic in the red-light sample;
  - the viewer opens just before impact with both cars seen;
  - timeline dashes run the whole length (solid, outlined, faint); the 10:30 proportion is dropped;
  - whole-number speeds, "too close to call" inside 2σ, feet;
  - no per-rule weight and no section numbers; the SHA-256 and Received time are in Technical details (the export
    already carries the hash);
  - the local landing drops the header's duplicate button.
- **Engine wording, not changed:** `engine.py:507` still says "oncoming traffic may run on a different phase (a
  protected left arrow)" for every inferred light. Changing it is a fault-code change, so it's Sid's call.
- **Hero:**
  - one asphalt stage (the renderer's `tone="asphalt"`), with the headline band above the cars and the controls
    below;
  - a low camera that refits to both cars at every gap (Sid chose zoom-out-with-gap): about 162 and 177 px at
    1.54 s, about 85 px at 4.0 s;
  - range 0.5-4.0 s;
  - car labels, and a gap line with its value in seconds and feet;
  - car A can be dragged;
  - the slider marks where the rule stops (past 3.4 s);
  - past 3.4 s the hero shows the engine's reason (the rule's 4.0 s limit less 2 × 0.28 s = 3.44 s, and no other
    rule), not "evidence isn't strong enough".
- Screenshots: `~/CrashLens-backups/redesign-phase1-review-20261223/hero-154.png`, `hero-400.png`.

## Phases 2-4 run (2026-12-23, one run, no stops; Sid's instruction)

Stops only for push, merge, deploy, deleting files, or changing how facts, rules or scoring work.

**Decisions made for Sid (log)**
1. Hero: 60 px edge margin vs 160 px cars. They conflict at 1440, so the newer 60 px rule wins: at 1.54 s the cars
   are about 150 px (A) and 156 px (B). The camera may turn up to 40 degrees around the cars to keep the smaller one
   longest. Phones keep 24 px (60 px a side would leave 270 px of stage).
2. `engine.py` inferred-light reason reworded (text only): "a light worked out from another approach can be wrong
   (for example during an all-red interval or a protected left-arrow phase)". The shipped red-light `verdict.json`
   text was updated to match; check-samples passes.
3. README "Why I built it", the writing sample and the clip permissions were left as placeholders in Sid's message:
   the section is left out, the copy is drafted without a voice sample, and the real clips stay local.

**Report only:** `docs/redesign/speed-sigma-investigation.md` (the ±31.7 mph is 1σ from the KITTI-TEST realistic
model, because only 1 of 4 simulated clicks snapped to paint; not a code bug; no published claim depends on it).

**More decisions made for Sid**
4. Landing samples block uses the road viewer (Compare first, at most 6 controls); the full SampleViewer with the true
   path stays on the Samples page.
5. "How it works" on the landing: one red-light frame, 4.4 s in, as recorded / measured (the real calibration clicks
   and B's tracked box, `scripts/how_it_works_frames.py`) / rebuilt in 3D (the viewer at the same moment). The marked
   lane lines come from the frame-0 calibration, drawn on the 4.4 s frame (straight road, camera car in its lane).
6. The old theme tokens were remapped onto the road palette in one place (`tailwind.config.js`), so every app screen
   moved at once; letter-spaced caps neutralised in CSS.
7. Upload: a drop area, then pre-filled questions three at a time; "Upload and analyze" is available at every group.
8. Calibrate: one instruction line; how-to, corner details and road setup closed.
9. Results: facts, disputes, evidence and reconstruction in closed sections after the rules.
10. Removed (didn't change what a person does next): the MEASURED/FILLED IN count badges (the line above says it),
    the inferred note under a fact (the sentence says it), per-rule weights, section numbers, the evidence hash in
    every header (it is in Technical details and the export), Credits' caps section markers.
11. Performance: every screen but the landing loads on demand; the samples viewer loads near the screen; the hero 3D
    starts when the page is idle. Lighthouse performance is 90 on both pages; 95 would need the hero 3D held until the
    first touch of the slider (a behaviour change, so left for Sid).
12. README: 888 words; the rest moved verbatim into docs/results.md, limitations.md, architecture.md,
    development.md. The original is backed up at `~/CrashLens-backups/README.before-redesign-20261223.md`.
13. Public header button reads "Run it on your computer".

**Skipped or blocked**
- The writing skill's mandatory references (`references/medium-routing.md`, `editing-integrity.md`,
  `required-checks.md` under the synced `writing` skill) are not on disk; its core rules were applied.
- "Why I built it", the writing sample and clip permissions: not supplied, so left out; real clips stay local.
- "Run it" commands were not re-tested from a fresh clone.
- The frontend-developer and Code Reviewer agents from subagents.cc were not installed (not needed).

**Needs Sid's OK**
- Deleting the unused `frontend/public/fonts/{Newsreader,Manrope,IBM-Plex-mono}-OFL.txt` (still bundled, unlinked).
- Pushing the branch and opening the PR; merging deploys Pages.
- Observation: in the red-light footage the lamps facing car A look red-lit while the facts say A had green.

**Review fixes (2026-12-23, `933806f`)**
- Red-light signal heads: truth.json has A green (head SA faces A) and B red (SB faces B), so the facts are right. The
  render showed B's red lenses from A's seat because each lens stuck out of its housing with only a top visor. A fix
  (thin flush lens, deep tunnel visors, matte visor) hides them, but every re-render with it makes the pipeline lose
  car B: lights detected fall from 122 to 24 and B's track breaks at frames 50-64, so the sample fails ("the other
  vehicle wasn't seen clearly"). Controls: the unpatched 417cabf scene re-rendered today still gives the correct
  verdict, so the visors alone cause it. The original clip is kept, the fix is saved as
  `~/CrashLens-backups/signal-visors-20261223.patch` and not committed. Needs Sid's decision.
- make eval at 933806f: wrong driver 0/4, correct 1, abstained 3 (unchanged).
- Fresh clone: make setup (30 s), make demo's commands on spare ports (site 200, all 8 bundled cases), make test pass.
  make demo itself wasn't run on 8000/5173 because Sid's own servers were using them.
- Done: 3,200 wording, phone hero, inferred everywhere, made-up demo label, Argoverse 2 credit, Samples page on the
  landing viewer with Truth in Options, calibrate in two steps, README models and TODO, old font licences deleted.

**Round 3 (2026-12-23, `70939bc`, `11423ae`)**: Sid kept the original clip. Confirmed in code that the pipeline reads
only the head over A's road (`reconstruct.signal_timeline`, `attribute_lights`) and works out B's; the viewer note and
"not read" wording follow from that (wording only, check-samples passes). 3D lenses read only within 40 degrees of their
axis; labels moved under the video; vehicle step opens on the suggestion and confirms before Ready; step bar lights one
step and is non-sticky on phones (it covered 84 px of video at 390); make eval unchanged (wrong driver 0/4); e2e 4/4.

**Progress:** Phases 2, 3 and 4 done (`1d1d3fc`..`e237ee0`). Deliverables: `~/CrashLens-backups/redesign-phases-2-4-20261223/`.

## Phase 0 findings

**Branches and deploy**
- `origin/main` is at `61c02b2` (PR #3, `fix/pages-deploy`). It contains all of `overhaul/3d-replay`,
  `fix/pages-deploy` and `wip/allus-overhaul`; those three have nothing left to merge.
- Local `main` is behind `origin/main` (at `2de7fb7`). This branch was cut from `origin/main`.
- `exp/calib-frame` holds one unmerged commit, the experiment note. It's kept unmerged on purpose.
- **Deploy:** `.github/workflows/pages.yml` deploys GitHub Pages on every push to `main`, so merging to `main`
  deploys.
- **Pages build and the leak check:** the build runs `vite build` with `VITE_STATIC=1` directly, not `make build`,
  so the real-clip leak check isn't in the deploy path. Today the real clips live in gitignored `backend/data/`, so
  none can reach the build; but nothing enforces it in the deploy job.
- CI (`ci.yml`) runs on every push and PR; the `samples` job runs only on PRs to `main`.

**Skills (section 8)**
- `writing` is present as `anthropic-skills:writing`.
- `the-humanizer` is present as `anthropic-skills:the-humanizer`.
- A different skill named `humanizer` (blader/humanizer, installed 2026-12-22) also sits in the project, untracked:
  `.agents/skills/humanizer`, the symlink `.claude/skills/humanizer`, and `skills-lock.json`. The brief names
  `the-humanizer`, so I'll use that one. Do you want the blader one kept?

**Agents (section 7)**
- **Will install, after reading each file in full:** `frontend-developer` and `Code Reviewer` from subagents.cc,
  into `.claude/agents/`, with unneeded tools removed. You'll see the final files.
- **Will create:** `.claude/agents/design-critic.md`, exactly as written in the brief.
- **Already available:** ECC's `a11y-architect`, `e2e-runner` and `react-reviewer`.
- **Not installing:** `ui-designer` and `whimsy-injector`.

## Conflicts in the brief

1. **No TypeScript scoring port exists.** Fault scoring is only in Python (`backend/crashlens/fault/engine.py`). The
   frontend mirrors the rule titles (`lib/plain.ts`), not the logic. Section 5 says to stop if the port can't take a
   changed gap.
2. **The left-turn sample has no left-turn facts.** The shipped left-turn sample (±1.5 px clicks, seed 1) abstains,
   and its facts include no `turning_left` and no `oncoming_ttc_s`. So § 545.152 can't start or stop applying by
   changing the gap: the facts that rule needs weren't produced for this sample.
3. **The 18 links-and-buttons limit vs the viewer.** The viewer alone has about 15 controls: sample chips, 4 modes,
   play, 3 speeds, scrubber, Jump to impact, Measurements, open case. With the header (4), hero (2) and footer (4),
   18 isn't reachable unless the viewer's controls are excluded from the count or cut.
4. **Section 0 is blank.** I'll ask once.
5. **carcrash1's B:** box 2 (track 40) was picked on 2026-12-17, and that run gives B 100 %. Section 0 asks again.
6. **The accuracy draft matches `resume-numbers.md`:** 16 % (simulated clicks), 20-36 % (automatic corners),
   2,461 of 3,200 abstained (clicked, smooth noise, `results/fault_noise_45e2753`).

## Open questions (for Sid)

1. The hero's interactive gap (conflicts 1 and 2). Choose one:
   - (a) a client-side TypeScript port of the left-turn rule's scoring, checked against the Python engine by a
     parity test (new code mirroring the scoring, not a change to it);
   - (b) on the local app only, call the backend's verdict endpoint with the changed fact;
   - (c) a different sample whose facts include the gap (one that produces `oncoming_ttc_s`), such as the left-turn
     run with exact clicks (not shipped; the shipped sample must match `make check-samples`).
2. The link budget: do the viewer's own controls count toward the 18?
3. Section 0: your text, a writing sample, clip permissions, and carcrash1's B.
4. Keep or remove the untracked blader `humanizer` skill files.
