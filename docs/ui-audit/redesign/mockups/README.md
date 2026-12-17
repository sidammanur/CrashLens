# Redesign: two design directions (static mockups)

Static HTML mockups, not the app. Built by `src/build.py` (one shared structure; each direction is its own tokens:
palette, fonts, radius, elevation). Content is the bundled demo case (`backend/fixtures/demo-left-turn`: split 9/91,
B failed to yield § 545.152, A 6 mph over § 545.351; A 41 mph and B 7 mph just before impact) and two frames of the
synthetic left-turn sample (`samples/left-turn/dashcam.mp4`). Fonts are bundled OFL files in `src/fonts/` (licences
alongside). The replay pane is a top-down schematic stand-in: the 3D scene is redesigned in the 3D step. The calibration
corner markers are illustrative, not placed on this frame's paint.

Shared rules in both: a 4-pt spacing scale (4, 8, 12, 16, 24, 32, 48, 64), a fixed type ramp (display 40/48,
h1 32/40, h2 24/32, h3 18/28, body 16/24, small 14/20, caption and label 12/16; narrow screens step headings down),
one radius scale per direction, one elevation style, numbers in a monospace face, drivers labelled A and B everywhere
(never colour alone), and contrast at or above WCAG AA for text.

| Screen | Direction A, 1440 | Direction A, 390 | Direction B, 1440 | Direction B, 390 |
|---|---|---|---|---|
| Landing | `a-landing-1440.jpg` | `a-landing-390.jpg` | `b-landing-1440.jpg` | `b-landing-390.jpg` |
| Calibration | `a-calibration-1440.jpg` | `a-calibration-390.jpg` | `b-calibration-1440.jpg` | `b-calibration-390.jpg` |
| Results | `a-results-1440.jpg` | `a-results-390.jpg` | `b-results-1440.jpg` | `b-results-390.jpg` |

## Direction A: Evidence report, refined

A refined evidence report. It keeps the identity (warm paper, ink, one ochre accent, IBM Plex) and fixes the execution: a serif-for-headings / sans-for-reading type ramp on fixed sizes, a 4-pt spacing scale, sections grouped as numbered report parts with rules between them, and 4 px corners with no shadows, so hierarchy comes from type, rules and whitespace rather than boxes. The verdict reads like the summary page of a forensic report; numbers are set in Plex Mono so measured values are scannable. Drivers are blue and burnt orange (distinguishable with every common colour-vision deficiency) and always carry their letter.

Tokens: paper `#f6f3ec`, surface `#fcfaf6`, ink `#1d1b17`, accent ochre `#8a4b08`, A `#1f5fae`, B `#a6481a`;
IBM Plex Serif (headings), Plex Sans (text), Plex Mono (numbers); radius 4 px; no shadows.

## Direction B: Instrument

A measurement instrument. Cool neutral greys on white, one deep teal accent reserved for primary actions and the current step, and a dark graphite top bar that frames the workspace. Public Sans (the US Web Design System's typeface, made for civic and legal forms) carries every heading and paragraph at one weight pair; JetBrains Mono sets measured numbers. Cards have 6-8 px corners and one hairline shadow level, used only to separate the verdict and panels from the canvas. The result reads like a precise tool's readout rather than a document. Drivers use the Okabe-Ito blue / vermillion pair, darkened for AA text contrast, and always carry their letter.

Tokens: canvas `#f3f5f7`, surface `#ffffff`, ink `#121820`, accent teal `#0b6560`, A `#0a64a4`, B `#b34700`;
Public Sans (all text), JetBrains Mono (numbers); radius 6 px (controls) and 8 px (cards); one hairline shadow.
