# Design B redesign: before/after and the anti-vibe-coded checklist

> Superseded by the "Measured" rerun in `checklist-measured.md`; this file is the design B record.

Every screen, before (`before/`, at commit `50513ee`, the old evidence-report look) and after (`after/`, design B
"Instrument", taken at commit `f581263`), at 1440 and 390 px wide. Content is the synthetic left-turn sample (case
`31c1cf24fe22`, made by `scripts/eval_samples.py` from `samples/left-turn`) and the bundled fixture `demo-left-turn`. No
real footage appears. `after/how-it-works-390.jpeg` shows the phone overflow found by the check below;
`after/how-it-works-390-fixed.jpeg` is the same page after the fix. The `after` shots predate the last
spacing commit (`360d61b`), which moves a few 2 px and 6 px gaps to 4 px and 8 px.

| Screen | Before 1440 | Before 390 | After 1440 | After 390 |
|---|---|---|---|---|
| Landing and upload steps | `before/landing-1440.jpeg` | `before/landing-390.jpeg` | `after/landing-1440.jpeg` | `after/landing-390.jpeg` |
| Calibration | `before/calibration-1440.jpeg` | `before/calibration-390.jpeg` | `after/calibration-1440.jpeg` | `after/calibration-390.jpeg` |
| Results (with evidence and export) | `before/results-1440.jpeg` | `before/results-390.jpeg` | `after/results-1440.jpeg` | `after/results-390.jpeg` |
| How it works | `before/how-it-works-1440.jpeg` | `before/how-it-works-390.jpeg` | `after/how-it-works-1440.jpeg` | `after/how-it-works-390-fixed.jpeg` |
| Credits | `before/credits-1440.jpeg` | `before/credits-390.jpeg` | `after/credits-1440.jpeg` | `after/credits-390.jpeg` |

## Checklist (from the master prompt), item by item

How each item was checked is in brackets. "Pass" means checked and met; "partial" says what is missing.

### Design direction

1. **One cohesive direction.** Pass. Design B tokens in `frontend/tailwind.config.js`: canvas, surface, ink, one teal
   accent, a warning brown, ok/bad, A/B. [Read every component's colour use; amber split by meaning: accent vs caution.]
2. **Spacing on a strict 4/8-point scale.** Pass. No spacing utility off the 4 px grid (the 2, 6, 10 and 14 px steps were
   replaced in `360d61b`). The arbitrary values left are the type ramp (28/36, 32/40, 40/48 px), the 1200 px container
   and the replay's 400/480 px height. [grep for `-0.5`, `-1.5`, `-2.5`, `-3.5` spacing classes: 0 left.]
3. **Typography: one heading and one body font, bundled, with a fixed ramp.** Pass, with one note. Public Sans is both
   the heading and the body face, and JetBrains Mono sets measured numbers and hashes, as the design B mockup specifies.
   Both are bundled from Fontsource (OFL, licence texts in `public/fonts/`), so no outside requests. Headings are 600
   over 400 body text; the ramp is 40/48, 32/40, 24/32, 18/28, 16/24, 14/20, 12/16, and nothing is smaller than 12 px.
4. **Colour: a small palette, accents only for hierarchy or state, A/B colourblind-safe and labelled, WCAG AA.** Pass.
   A `#0a64a4` and B `#b34700` (Okabe-Ito blue and vermillion, darkened) always carry their letter. Every text colour
   is at or above 4.5:1 on canvas, card and sunken backgrounds. The lowest is B on sunken grey at 4.85:1; white on the
   accent button is 6.90:1. [Computed with the WCAG formula for every text token.]
5. **One shared component library, one radius scale, one elevation.** Partial. In place: `lib/ui.ts` (button
   variants and sizes, card, input, textarea, badge tones, one focus ring) and `components/ui.tsx` (Button, Card,
   Badge, Skeleton, EmptyState, ErrorState). Every button-styled control uses the button recipes; the inline "remove" links and the earlier-cases rows are deliberately styled as links and rows. Tabs (`CameraTabs`), Stepper
   (`CaseStepper`) and Modal (`DisputeDialog`) are single shared components. Radii are 6 px for controls and 8 px for
   cards, and `shadow-hair` is the only shadow. Missing: a Toast (the app has no toasts) and a Tooltip component
   (hints use the native `title`); the Skeleton is built but the screens still show a "Loading…" line.
6. **Motion: subtle and purposeful, respecting prefers-reduced-motion.** Pass. The global no-transition rule stays. The
   one animation, the split bar easing to a new value after a dispute, is skipped under reduced motion
   (`lib/useTween.test.ts`). The replay's camera easing is the content itself.
7. **Banned items.** Pass. No gradients, sparkles, emoji, testimonials, social icons, generic taglines, glassy headers,
   mismatched radii or placeholder text. The header is solid graphite.

### Structure

8. **Landing.** Pass. It has the specific headline, the three steps, the limits line ("Texas statutes only · two
   vehicles · one forward-facing camera · an evidence summary, not legal advice"), "Analyze a dashcam video" (moves
   focus to the upload form), and "Explore a sample case". The sample card shows the sample's real verdict, read from
   the case, and appears only when that case is installed. [`Landing.test.tsx`, 5 tests.]
9. **Upload flow.** Partial. Three numbered steps (video, the crash, the camera car) with idle, drag-over, invalid-file
   and uploading-with-progress states and plain errors with a next step [`UploadScreen.test.tsx`]. Not audited: that
   every async action elsewhere shows loading feedback.
10. **Calibration.** Pass. The video and scrubber stay fixed, the side panel is in collapsible sections, and each
    corner's status sits next to it (restyled only; behaviour unchanged).
11. **Results order.** Pass. 01 verdict card, 02 replay with the original video, 03 rule cards, 04 evidence and
    disputes, 05 add evidence and export, 06 reconstruction details (scene reliability, vehicle types, Blender render,
    technical details).
12. **Grid and container widths.** Pass. One 1200 px container for the top bar, every page and the footer.
13. **Responsive at 390, 768, 1024 and 1440.** Pass. No horizontal scroll on any screen at any of the four widths
    [`scrollWidth` measured]. At 390 the facts table stacks and the trail legend sits under the replay.
14. **Accessible.** Pass, for what was checked. One focus ring everywhere. The camera tabs are one tab stop with arrow
    keys [`CameraTabs.test.tsx`], the scrubber is a native range input, and the dispute dialog traps focus and closes
    on Escape. The hero image has alt text, and contrast is item 4. The stepper is a status display, not interactive.
15. **Technical fundamentals.** Pass, with one note for deployment. Page title, meta description, theme colour, SVG
    favicon, Open Graph title, description and image, and a footer with "© 2026 CrashLens contributors", How it works,
    Credits & licenses and a working GitHub link. The OG image URL is relative until the deployed base URL is known.
16. **Test every link and button.** Links: pass. All 55 unique links on all pages were followed. 54 answered 200;
    `www.uvicorn.org` timed out and now points at the project's source. Buttons: partial. Covered by the component
    tests and by clicking through the screens above, but not every button was clicked on every screen.
