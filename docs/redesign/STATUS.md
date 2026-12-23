# Redesign status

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
- **Still to do in Phase 1:**
  - capture `frontend/public/landing/hero/still.jpg` from the hero stage;
  - the checks against sections 1 and 4;
  - design-critic (create the agent file), at most two rounds;
  - remove one more thing;
  - four screenshots and a 10-second drag recording.

## Next

Phase 1, in progress:
1. Overpass fonts.
2. The landing hero: asphalt stage, the still, then the 3D, and the slider over the sweep.
3. The top of the results page: the verdict sentence and range, then the viewer, with at most 6 controls visible.
4. The checks against sections 1 and 4, design-critic (two rounds at most), and removing one more thing.
5. Four screenshots and a 10-second drag recording. Then stop.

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
