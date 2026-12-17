# "Measured" redesign: before/after and the anti-vibe-coded checklist (rerun)

This rerun covers the "Measured" direction. The earlier design B checklist (`checklist.md`) is kept as it was.

**Screenshots.** `before-after-20261217-c/` has every screen at 1440 and 390 px, as 1× JPEG copies under 3 MB in all. The full-size PNGs are local and gitignored (`full/`).
- **Before** is the evidence-report look as it stood before the overhaul (`full/v3-before-overhaul-e`).
- **After** is this branch.

**Content.** The screens show two cases, both synthetic. No real footage appears.
- `31c1cf24fe22` is the left-turn sample, made by `scripts/eval_samples.py` from `samples/left-turn`.
- `demo-left-turn` is the bundled fixture.

| Screen | Before | After |
|---|---|---|
| Landing | `before/landing-{1440,390}.jpg` | `after/landing-{1440,390}.jpg` |
| How it works | `before/how-it-works-{1440,390}.jpg` | `after/how-it-works-{1440,390}.jpg` |
| Credits | `before/credits-{1440,390}.jpg` | `after/credits-{1440,390}.jpg` |
| Results (verdict, replay, rules, facts, evidence, export, corrections) | `before/results-{1440,390}.jpg` | `after/results-{1440,390}.jpg` |
| Calibration | `before/calibration-{1440,390}.jpg` | `after/calibration-{1440,390}.jpg` |

In the results screens, case `31c1cf24fe22` correctly shows "Not enough evidence": no rule fires for it. The big-number verdict states (single, range, likely) are covered by tests, and the landing's rules demo shows the single state ("B · 91 %").

## Checklist, item by item

The method used for each check is in brackets.

### Design direction

1. **One cohesive direction.** Pass. The type is Newsreader for display (with a teal italic accent), Manrope for the UI and body, and IBM Plex Mono for the system layer. The colours are ink `#101828` on paper `#fcfbf8`, hairline `#e5e7eb`, graphite `#111318`, one teal accent `#0b6560`, A `#2a52be` and B `#b34700`. Marketing cards and media are rounded; system elements are square. [Read `tailwind.config.js` and every component's class use.]

2. **Shared system pieces.** Pass. These are `components/system.tsx` (SectionMarker `// 01 · NAME`, MeasuredRow, SystemLink, ProductWindow, AppWindow) and `components/ui.tsx` (Button, Card, Badge, Pill, Accordion, NumberedRow, DarkPanel, Reveal, Skeleton, ErrorState, EmptyState).

3. **Measured numbers never round in our favour.** Pass.
   - Every row is MEASURED, CITED or BY DESIGN, with its source link and a blunt footnote.
   - `lib/verdictDisplay.ts` shows a single big percentage only when confidence is normal and the plausible range is at most 20 points wide.
   - Otherwise it shows the range ("B · 50–100 %") or "likely responsible", with the reason in the footnote.
   - The rule applies in the results, the landing demos and the recorded dispute demo. The export already writes the range and confidence as text. [`verdictDisplay.test.ts`, 5 tests, one per state.]

4. **Colour contrast (WCAG AA).** Pass. Every text token is at least 4.5:1 on page, card, accent-soft and warn-soft backgrounds. [Computed with the WCAG formula.]
   - The lowest pair is B on accent-soft, at 4.85:1.
   - Muted slate-500 is 5.41:1 on page.
   - White on the accent button is 6.90:1.
   - Muted text on graphite is 7.87:1.
   - The one slate-600 use was a decorative arrow. It is now slate-500.

5. **Motion is purposeful and respects reduced motion.** Pass.
   - The motion consists of the reveal on scroll, the hero trace, the demo playthroughs (paused off-screen) and the split-bar tween.
   - All of them stop or show their final state under `prefers-reduced-motion`.
   - [`useTween.test.ts`, plus `reducedMotion()` guards in HeroTrace, DemoReplay, DemoDispute and Reveal.]

6. **No third-party asset, logo or copy.** Pass.
   - No Allus, Managent or Linear name, asset or copy appears in the app, public files, backend or docs. [`git grep -i` for allus, managent and linear in frontend/src, frontend/public, index.html, backend/crashlens, README and docs: 0 hits outside unrelated maths words.]
   - Every image comes from CrashLens itself: renders and traces of the synthetic samples.
   - The fonts are bundled under the OFL. Only the three licences in use remain in `public/fonts/`.

### Structure

7. **Landing order.** Pass. Header, then the split hero with a trace generated from the real sample scene, then 01 THESIS, 02 SYSTEM, 03 DEMOS (a: the replay, b: the rules with the real verdict, c: the recorded dispute), 04 VALIDATION, 05 WHAT IT CHECKS, 06 LIMITS and 07 FAQ. It ends with the closing dark panel and the graphite footer. [`Landing.test.tsx`]

8. **App screens.** Pass.
   - Stepper: a six-step mono stepper in the real order (Calibrate and Other vehicle share a screen).
   - Calibration: reticle corners with mono labels.
   - Results:
     - the measured verdict block;
     - the replay in a window frame;
     - numbered rule rows;
     - the facts table with sample-kind badges;
     - the dispute log and the corrections log;
     - accordions.

9. **Location-type correction.** Pass. It is handled like a dispute:
   - it is recorded with the verdict before and after;
   - only reconstruction, facts and verdict re-run, from the saved detections;
   - it is listed in the exported report.
   [`test_location_correction.py`, 4 tests]

### Loading, errors, flows

10. **Loading feedback for every async action.** Pass. [`loadingFeedback.test.tsx`; e2e below]
    - The audit found five actions without feedback. Each now says so while it waits:
      - Blender render start ("Starting…");
      - police-report pre-fill ("Reading the report…");
      - failed-case retry ("Retrying…");
      - vehicle-type re-run ("Re-running…");
      - dispute reset ("Resetting…").
    - Impact confirm ("Confirming…") and add evidence ("Adding…") now say so too.
    - The five "Loading…" lines are now labelled skeletons in the shape of what is coming:
      - results;
      - calibration;
      - impact;
      - earlier cases;
      - the dispute demo.

11. **End-to-end test** (`make e2e`, Playwright, the real app and API on a temporary data folder). Pass: 3 flows, all green.
    - The flows are:
      - landing → sample case → replay controls → dispute → reset;
      - a case of your own → add evidence → export;
      - landing → the three upload steps → analysis → impact → calibration.
    - Each fails on any console error or page error, on a click with no visible effect, and on a delayed request with no loading state.
    - Issues the test found, now fixed:
      - Sample links led back to the landing in a fresh session.
      - Absent calibration, absent reconstruction report and "no type change" answered 404 instead of a normal empty answer.
      - Bundled samples polled a pipeline status they don't have.

### Technical

12. **Responsive at 390, 768, 1024 and 1440.** Pass. No horizontal scroll on the landing, How it works, Credits, upload, a real-video case or the sample case at any of the four widths. [`scrollWidth` measured per page.]
    - The scene-reliability list now stacks on phones; before, its values were squeezed into a narrow column.

13. **Lighthouse, production build.** Pass.

    | Score | Mobile | Desktop: landing | Desktop: results (sample case) |
    |---|---|---|---|
    | Performance | not scored | 100 | 100 |
    | Accessibility | 100 | 100 | 100 |
    | Best practices | 100 | 100 | 100 |
    | SEO | 100 | 100 | 100 |

    - Desktop rerun on 2026-12-17 (Lighthouse 12, desktop preset, `vite preview` of the production build). The results
      page first scored Performance 88 and Accessibility 97: the case page started nearly empty, so the footer began on
      screen and jumped (CLS 0.20), and the 3D canvas had a label without a role. Both are fixed (CLS 0, LCP 0.6 s).

    - Slow 4G with a 4× CPU slowdown at 390: LCP 1.6 s, CLS 0.03.
    - The one remaining failed audit is `llms.txt`, which is optional.

14. **Per-page titles and meta, OG image.** Pass. Each page sets its own title and description. The OG image is our own render of the synthetic left-turn sample. Its URL is relative until the deployed base URL is known.
