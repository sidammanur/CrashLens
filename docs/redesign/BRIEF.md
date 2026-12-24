# CrashLens: full redesign and rewrite

Save this file as `docs/redesign/BRIEF.md` in the repo and work from it. It replaces every earlier design brief (Instrument, Measured, the Allus version). Where an older doc disagrees with this one, this one wins.

## 0. Filled in by Sid before you start

- **Why I built CrashLens, in my own words (3 to 5 sentences, typed by me):** [FILL IN]
- **Writing sample (1 to 3 paragraphs I wrote without AI):** [FILL IN]
- **Real clips:** I have permission to publish [carcrash1.mp4 / dashcam-rear-end.mp4 / both / neither]. It covers public web hosting: [yes / no]
- **Which car is B in carcrash1:** [FILL IN]

If any of these are blank, ask me once, all in one message. Do not make up the answers.

## 1. What is wrong now

I hate the current UI. It looks AI-generated and it is cluttered. These were measured on the live landing page at 1440 px on 22 December:

| | Now | Limit for the redesign |
|---|---|---|
| Page height | 8,220 px | 3,800 px |
| Words | about 800 | 260 |
| Links and buttons | 50 | 18 |
| Text styles (font, size and weight) | 21 | 6 |
| Blocks between header and footer | 8 | 4 |

Why it reads as generated:

1. Cream background, high-contrast serif headline, and one phrase in coloured italics. Thousands of AI-made sites look like this. Ours repeats that headline trick in almost every section.
2. Every section has the same shape: small mono caps label, two-line slogan, row of cards.
3. The slogans are templates: "Measured, not guessed." "Built to be checked, not trusted." "One video in. A cited answer out." "Less guessing. More evidence."
4. Numbered 01 to 04 cards for things that are not a sequence.
5. Decoration that means nothing to a visitor: the `● ○ ·` dividers, the hero grid, mono captions, arrows on everything.
6. It says the same things several times. Samples show up as a hero still, a viewer, a rules panel and a separate page. Limits show up in the validation cards, the limits list, the FAQ and the footer.

Bugs to fix along the way:

- The right half of the hero is empty at 1440.
- Jumping to `#validation` showed the section almost invisible two seconds later, because of the scroll-reveal animation.
- The reconstruction half of Compare stays blank for several seconds after load.
- "NOT SEEN YET" signal chips cover the viewer before there is anything to say.
- The main button says "Analyze a video", but on the public site it opens `git clone` instructions.
- Spelling mixes "metres" and "center". Use US spelling everywhere.

## 2. Rules

- Work on a new branch, `redesign/road`, cut from current `main`. First confirm the state of `main`, the Pages deploy and any open branches.
- Never push, merge or deploy without my OK. Merging to `main` may deploy, so check that first.
- Never delete or overwrite a file without asking.
- No changes to pipeline, fact, rule or scoring code. If something seems to need one, stop and tell me.
- Gate commits on `make test`'s exit code. Run `make eval` once at the end. Wrong-driver count must not change.
- Every number shown must match `docs/resume-numbers.md` and its results file.
- Reports: 12 lines at most. Put detail in files.
- Keep `docs/redesign/STATUS.md` current (done, next, open questions) so I can `/clear` between phases.

## 3. References: take one idea from each

Open each site at 1440 and 390 before designing. Take the idea listed and nothing else. No copied layouts, wording, logos, illustrations, icons or colour schemes. I am in contact with people at some of these companies, so a lookalike would embarrass me.

| Site | The idea to take | Leave behind |
|---|---|---|
| https://ergodex.ai/ | The hero is a working toy. You drag a block on a chip and the timing number changes, so you understand the product by touching it. The whole homepage is one hero and three short text blocks. | Near-black with orange, the serif headline, circuit-trace borders, the robot, the terminal |
| https://www.allus.ai/ | Labels sit directly on real footage, at large size. | Serif italic accents, card grids, the inputs-to-outputs diagram, the dark closing panel |
| https://managent.tech/ | It shows the real product screen doing real work, and says where each number came from. | ASCII art, all-mono text, numbered section rules |
| https://linear.app/ | App screens that hold a lot of information and still feel calm, through alignment and restraint. | Its dark gradient marketing style |

## 4. Design direction: the road

Take the look from the subject. Lane paint, asphalt, highway signs and survey marks are specific to CrashLens, and no reference site uses them.

**Type.** Overpass for everything. It is an open-source (OFL) family based on the lettering on US highway signs. Use Overpass Mono only for measured values and code. Drop Newsreader, Manrope and IBM Plex Mono. Bundle the fonts locally and regenerate the licence data. Six text styles in total, sentence case, left-aligned. No italics for emphasis and no letter-spaced caps labels.

**Colour.** Starting values; adjust them to pass WCAG AA:

- Page: cool light grey `#F3F4F4`. Not cream.
- Text: `#1B1D1F`. Secondary text: `#565B60`.
- Asphalt, for the 3D stage and video surroundings: `#2C2F32`.
- Lane yellow `#F5B800`: the only accent. Use it for the primary button (dark text on it), the current position on the timeline and the focus ring. Never as text on a light background.
- Car A blue `#2563C9` and Car B vermilion `#C8431B` (used as `#BF3F19`: `#C8431B` is 4.46:1 as text on the page, under AA): only for the two cars and their data. Always labelled as well.
- Red, yellow and green signal colours: only for an actual traffic light state.

**Shape.** One radius (4 px). One hairline. No shadows, gradients, glass or blur. A card needs a reason: use one only for something a person can pick up, compare or act on. Group everything else with space and alignment.

**Signature.** The lane line. A single dashed centre line, drawn to the real US proportion (10 ft dash, 30 ft gap), serves as the timeline scrubber in the viewer. Dashes are filled where position was measured, outlined where it was filled in, and absent where it was assumed. This is the one distinctive element. Do not scatter dashes around as decoration.

**Motion.** Only when someone drags, plays or changes something. No scroll reveals, so content is visible the moment it is on screen. Respect `prefers-reduced-motion`.

## 5. Landing page: four blocks

**Header.** Wordmark, then Samples, How it works, GitHub, and one button. Nothing else.

**Block 1: the hero you can use.** Full-width asphalt stage with the left-turn sample seen from above at an angle. The headline sits on it at the left.

- Headline: `Dashcam footage, quantified`
- Under it: `CrashLens takes a crash video from one dashcam, works out where both cars were and how fast they were going, and checks that against Texas traffic law.`
- The visitor drags the oncoming car closer or farther along its lane. The gap in seconds updates, and the left-turn rule (§ 545.152) starts or stops applying.
- Drive it with precomputed real engine output (corrected 2026-12-23, Sid's answer to Phase 0: there is no TypeScript scoring port). `backend/scripts/hero_gap_sweep.py` runs the Python fault engine over the left-turn sample's facts from the run with exact calibration clicks (the ±1.5 px run has no turning or gap facts; the caption says so), changing only the gap fact in 0.1 s steps plus the measured value and keeping its measured uncertainty. It saves the verdict, range, confidence and rule status per step to `frontend/public/landing/hero/gap-sweep.json`. The slider snaps to those steps. `backend/tests/test_hero_gap_sweep.py` regenerates the file and fails if it differs. No TypeScript port, no engine changes, no toy formula.
- It opens on the measured values. Once dragged, it says `What if`, with a button to go back to the measured case.
- Works by mouse, touch and keyboard (a real slider with a spoken value).
- A still image of the same frame shows straight away while the 3D loads. There is never a blank or grey box.
- Public site button: `Watch a sample`. Local app button: `Analyze a video`.

**Block 2: samples.** The viewer, once, at full container width. Compare is the default mode.

- One row of sample names above it. Real clips come first if section 0 allows it.
- One line under it: what happened and what CrashLens concluded.
- Signal state appears only once a signal has been seen.
- Remove the separate landing panels that repeat the samples.

**Block 3: how it works.** The same video frame three times: as recorded, with the cars and lane lines marked, and as the 3D scene. One or two plain sentences under each. Real output only.

**Block 4: how accurate it is.** One short paragraph and a link to the full results. Draft, to be checked against the current numbers:

> With lane corners clicked by hand, speed is typically off by about 16%. With automatic corners it's 20 to 36%. CrashLens gives no verdict when the evidence is weak, and in testing that was most of the time: 2,461 of 3,200 trials.

Say that the clicks were simulated and the crashes were rendered.

**Footer.** One line: GitHub, Credits, License, "Not legal advice".

**Removed from the landing page:** the validation cards, the four-rules section, the "Why CrashLens" cards, the limits list, the FAQ and the closing panel. Anything a visitor still needs goes on How it works, once.

## 6. App screens

Each screen has one main job and one yellow button.

- **Upload:** a drop area and nothing else. Questions come next, two or three at a time, and most are pre-filled.
- **Calibrate:** the video fills the screen. Show one instruction at a time ("Click where this dash starts"). Advanced settings are closed by default.
- **Pick the other car:** the frame with numbered boxes. Tap one.
- **Results:** in this order:
  1. The verdict as a sentence, such as "Driver B is probably mostly at fault. Low confidence." with the range next to it.
  2. The viewer.
  3. The reason: one row per rule that applied, with a link to the moment in the video.
  4. Everything else (facts, evidence, corrections, reconstruction quality) in tabs or closed sections.
- Low confidence must never appear under a single large percentage.
- Remove any label, badge or caption that does not change what the person does next. List what you removed.

Keep every feature. This is about when things appear, not whether they exist.

## 7. Agents

I looked through subagents.cc (104 agents). Most of the design ones would make this worse, so use this short list.

| Job | Agent | Notes |
|---|---|---|
| Design and all copy | You, the main session | One author. Splitting design across agents is how it became a patchwork. |
| Building components | `frontend-developer` from subagents.cc | Its most-downloaded agent. Give it finished specs, never open design questions. |
| Design criticism | `design-critic`, defined below | Read-only |
| Accessibility | `a11y-architect` from the ECC plugin | Already installed |
| Click-through tests | `e2e-runner` from the ECC plugin | Already installed |
| Code review | `Code Reviewer` from subagents.cc, or ECC's `react-reviewer` | One of them, once, at the end |

Do **not** install `ui-designer` from subagents.cc. Its instructions ask for glass morphism, gradient hero overlays, card layouts and "TikTok-worthy visual moments". Skip `whimsy-injector` too, since it is written to run after every UI change and add playful elements.

Read any third-party agent file in full before installing it. Install it in this project's `.claude/agents/`, remove tools it does not need, and show me the final file. Run agents one at a time. They use a lot of tokens.

Create `.claude/agents/design-critic.md`:

```markdown
---
name: design-critic
description: Reviews CrashLens screenshots against docs/redesign/BRIEF.md. Read-only.
tools: Read, Glob
---
You review screenshots of CrashLens. You did not design it, and you do not suggest additions.

For each screenshot, answer:
1. What does a first-time visitor think this is after five seconds?
2. What are the first three things the eye lands on? Should they be?
3. What can be removed without losing anything a visitor needs? Name at least three.
4. Which parts could belong to any startup's site? Be specific.
5. Does it look like any reference site in section 3? Say which part.
6. Which limits in sections 1 and 4 are broken?

End with PASS or REVISE and the single most important change. Never praise.
```

## 8. Copy: the writing and humanizer skills

Use both skills on every word of the site and the README. Look for `writing` and `the-humanizer` (they may be listed with a prefix). If either is missing, stop and tell me. Do not imitate it from memory.

For each page:

1. Draft with `writing`, using my sample from section 0 for voice.
2. Run `the-humanizer` as a review.
3. Check facts again. Every number, statute and limitation must survive unchanged in meaning.

When the skills disagree, `writing` wins. In particular:

- Do not invent anecdotes, feelings, first-person experience or deliberate mistakes to sound human.
- Do not leave `[ADD EXAMPLE]` placeholders in anything that ships. Ask me.
- Skip the humanizer's self-update step. Do not edit the skill files.

Not allowed anywhere on the site or in the README:

- "X, not Y" and "Less X. More Y." slogans, and pairs of short dramatic sentences
- Headings that tease. A heading says what is in the section.
- "Every number has a...", "Built to be...", "Runs on your machine" as a feature title
- Em dashes, rows of `·` separators, and arrows inside text
- Stacked caveats. State a limit once, plainly, where it matters.
- Adjectives about ourselves: honest, blunt, transparent, robust, seamless, powerful

Read each page aloud. If I would not say it to another student, rewrite it.

## 9. README

It is now roughly 6,000 to 7,000 words. The target is 600 to 900. Someone should understand the project in 30 seconds and have it running in 5 minutes.

Order:

1. `CrashLens`, then one sentence saying what it does.
2. A GIF or screenshot of Compare mode, and a link to the live demo.
3. Why I built it: my text from section 0. Fix typos only.
4. How it works: one paragraph per main step, five at most, and one diagram.
5. How accurate it is: one small table and two sentences on what limits it.
6. Run it: the commands, tested from a fresh clone.
7. What it can't do: five bullets at most.
8. Who built it, the license, credits.

Move everything else, without losing any of it, into `docs/results.md`, `docs/limitations.md`, `docs/architecture.md` and `docs/development.md`, and link to them. The site links to README anchors such as `#known-limitation`, so update those links and test them. Remove the leftover `<!-- [demo GIF] ... -->` comment. No emoji headings, no badge wall (one CI badge is fine), no bold lead-in on every bullet. The Team and License sections stay as they are until I give you the details.

## 10. Phases and stops

**Phase 0: check.** Report the state of the branches and deploy, whether both skills are present, which agent files you will install, and any conflict you see in this brief. Then **stop**.

**Phase 1: design checkpoint.** Build only the landing hero and the top of the results page, with real data. Before showing me anything:

- Check it against sections 1 and 4 and count the numbers.
- Run `design-critic` on the screenshots and make its main change. Two rounds at most.
- Remove one more thing.

Show me four screenshots (landing and results, at 1440 and 390) and a 10-second recording of the hero being dragged. **Stop.**

**Phase 2: build.** The rest of the landing page, then the app screens. Show me one screenshot per screen at 1440. **Stop.**

**Phase 3: words.** The site copy and the README, as section 8 describes. Show me the full text of both in one file so I can edit it. **Stop.**

**Phase 4: finish.**

- `make test`, `make e2e`, `make eval`
- Lighthouse on the landing and results pages, 95 or higher in all four categories
- Keyboard-only run through the main flows
- 390, 768, 1024 and 1440 px, with no sideways scrolling
- No blank viewer, dead button, broken link or console error
- A before-and-after table for section 1

Then **stop** so I can test with `make dev`. I will say when to open the pull request and when to deploy.
