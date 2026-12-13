"""Static design-direction mockups (not the app): writes direction-a.html and direction-b.html next to this file.

Each page has three screens (?screen=landing|calibration|results). Content is the bundled demo case (demo-left-turn)
and a frame of the synthetic left-turn sample: nothing invented. Fonts are local OFL files in fonts/.

    python docs/ui-audit/redesign/mockups/src/build.py
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent

DIRECTIONS = {
    "a": {
        "title": "Direction A: Evidence report, refined",
        "fonts": [("Plex Serif", "ibm-plex-serif-latin-400-normal", 400), ("Plex Serif", "ibm-plex-serif-latin-600-normal", 600),
                  ("Plex Sans", "ibm-plex-sans-latin-400-normal", 400), ("Plex Sans", "ibm-plex-sans-latin-600-normal", 600),
                  ("Plex Mono", "ibm-plex-mono-latin-400-normal", 400)],  # fmt: skip
        "vars": {
            "--bg": "#f6f3ec", "--surface": "#fcfaf6", "--sunken": "#efebe2", "--ink": "#1d1b17", "--ink-2": "#4a463e",
            "--ink-3": "#6a655a", "--line": "#d9d3c5", "--line-strong": "#b9b2a2", "--accent": "#8a4b08",
            "--accent-ink": "#ffffff", "--accent-soft": "#f3e6d3", "--ok": "#2f6b3f", "--warn": "#8a4b08",
            "--bad": "#9b2a22", "--a": "#1f5fae", "--b": "#a6481a", "--a-soft": "#e3ebf6", "--b-soft": "#f6e5dc",
            "--head": "'Plex Serif', Georgia, serif", "--body": "'Plex Sans', system-ui, sans-serif",
            "--mono": "'Plex Mono', ui-monospace, monospace", "--r": "4px", "--r-lg": "4px",
            "--shadow": "none", "--head-weight": "600", "--topbar": "#f6f3ec", "--topbar-ink": "#1d1b17",
        },  # fmt: skip
        "rationale": (
            "A refined evidence report. It keeps the identity (warm paper, ink, one ochre accent, IBM Plex) and "
            "fixes the execution: a serif-for-headings / sans-for-reading type ramp on fixed sizes, a 4-pt spacing "
            "scale, sections grouped as numbered report parts with rules between them, and 4 px corners with no "
            "shadows, so hierarchy comes from type, rules and whitespace rather than boxes. The verdict reads like "
            "the summary page of a forensic report; numbers are set in Plex Mono so measured values are scannable. "
            "Drivers are blue and burnt orange (distinguishable with every common colour-vision deficiency) and "
            "always carry their letter."
        ),
    },
    "b": {
        "title": "Direction B: Instrument",
        "fonts": [("Public Sans", "public-sans-latin-400-normal", 400), ("Public Sans", "public-sans-latin-600-normal", 600),
                  ("JetBrains Mono", "jetbrains-mono-latin-400-normal", 400)],  # fmt: skip
        "vars": {
            "--bg": "#f3f5f7", "--surface": "#ffffff", "--sunken": "#eef1f4", "--ink": "#121820", "--ink-2": "#3d4652",
            "--ink-3": "#5b6470", "--line": "#dde2e8", "--line-strong": "#c3cad3", "--accent": "#0b6560",
            "--accent-ink": "#ffffff", "--accent-soft": "#e2f1ef", "--ok": "#1f6b3a", "--warn": "#8a5a00",
            "--bad": "#a3281d", "--a": "#0a64a4", "--b": "#b34700", "--a-soft": "#e2eef7", "--b-soft": "#f8e9df",
            "--head": "'Public Sans', system-ui, sans-serif", "--body": "'Public Sans', system-ui, sans-serif",
            "--mono": "'JetBrains Mono', ui-monospace, monospace", "--r": "6px", "--r-lg": "8px",
            "--shadow": "0 1px 2px rgba(18,24,32,.06), 0 1px 1px rgba(18,24,32,.04)", "--head-weight": "600",
            "--topbar": "#121820", "--topbar-ink": "#f3f5f7",
        },  # fmt: skip
        "rationale": (
            "A measurement instrument. Cool neutral greys on white, one deep teal accent reserved for primary actions "
            "and the current step, and a dark graphite top bar that frames the workspace. Public Sans (the US Web "
            "Design System's typeface, made for civic and legal forms) carries every heading and paragraph at one "
            "weight pair; JetBrains Mono sets measured numbers. Cards have 6-8 px corners and one hairline shadow "
            "level, used only to separate the verdict and panels from the canvas. The result reads like a precise "
            "tool's readout rather than a document. Drivers use the Okabe-Ito blue / vermillion pair, darkened for "
            "AA text contrast, and always carry their letter."
        ),
    },
}

CSS = """
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
html{font-size:16px}
body{background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:24px;-webkit-font-smoothing:antialiased}
.t-display{font-family:var(--head);font-weight:var(--head-weight);font-size:40px;line-height:48px;letter-spacing:-.01em}
.t-h1{font-family:var(--head);font-weight:var(--head-weight);font-size:32px;line-height:40px}
.t-h2{font-family:var(--head);font-weight:var(--head-weight);font-size:24px;line-height:32px}
.t-h3{font-family:var(--body);font-weight:600;font-size:18px;line-height:28px}
.t-body{font-size:16px;line-height:24px}
.t-small{font-size:14px;line-height:20px}
.t-caption{font-size:12px;line-height:16px;letter-spacing:.02em}
.t-label{font-size:12px;line-height:16px;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--ink-3)}
.mono{font-family:var(--mono)}
.muted{color:var(--ink-2)} .subtle{color:var(--ink-3)}
a{color:var(--accent);text-underline-offset:3px}
.container{max-width:1200px;margin:0 auto;padding:0 32px}
.topbar{background:var(--topbar);color:var(--topbar-ink);border-bottom:1px solid var(--line)}
.topbar .row{display:flex;align-items:center;justify-content:space-between;height:64px}
.brand{font-family:var(--head);font-weight:600;font-size:18px;line-height:28px;letter-spacing:.04em}
.nav{display:flex;gap:24px;align-items:center}
.nav a{color:inherit;text-decoration:none;font-size:14px;line-height:20px;opacity:.85}
.nav a.btn-primary{color:var(--accent-ink);opacity:1}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;height:40px;padding:0 16px;border-radius:var(--r);font-family:var(--body);font-size:14px;line-height:20px;font-weight:600;border:1px solid transparent;text-decoration:none;cursor:pointer}
.btn-lg{height:48px;padding:0 24px;font-size:16px;line-height:24px}
.btn-primary{background:var(--accent);color:var(--accent-ink)}
.btn-secondary{background:var(--surface);color:var(--ink);border-color:var(--line-strong)}
.btn-ghost{background:transparent;color:var(--accent);padding:0 8px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.badge{display:inline-flex;align-items:center;gap:4px;height:24px;padding:0 8px;border-radius:var(--r);font-size:12px;line-height:16px;font-weight:600}
.badge-ok{background:#e6f0e9;color:var(--ok)} .badge-warn{background:var(--accent-soft);color:var(--warn)} .badge-bad{background:#f6e3e1;color:var(--bad)}
.chip-a{background:var(--a-soft);color:var(--a)} .chip-b{background:var(--b-soft);color:var(--b)}
.dot{width:12px;height:12px;border-radius:999px;display:inline-block}
.stepper{border-bottom:1px solid var(--line);background:var(--surface)}
.stepper ol{display:flex;gap:24px;list-style:none;height:48px;align-items:center}
.stepper li{display:flex;align-items:center;gap:8px;font-size:14px;line-height:20px;color:var(--ink-3)}
.stepper .n{width:24px;height:24px;border-radius:999px;border:1px solid var(--line-strong);display:flex;align-items:center;justify-content:center;font-size:12px;line-height:16px;font-weight:600}
.stepper .done .n{background:var(--sunken);border-color:var(--sunken);color:var(--ink-2)}
.stepper .cur{color:var(--ink);font-weight:600} .stepper .cur .n{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.footer{border-top:1px solid var(--line);margin-top:64px}
.footer .row{display:flex;justify-content:space-between;align-items:center;gap:16px;height:64px;font-size:14px;line-height:20px;color:var(--ink-3)}
.footer nav{display:flex;gap:24px} .footer a{color:var(--ink-2)}
.hr{border:0;border-top:1px solid var(--line)}
/* landing */
.hero{display:grid;grid-template-columns:1fr 1fr;gap:48px;align-items:center;padding:64px 0 48px}
.hero .lede{margin-top:16px;max-width:560px}
.hero .ctas{display:flex;gap:16px;margin-top:32px;flex-wrap:wrap}
.hero .limits{margin-top:24px}
.preview{overflow:hidden}
.preview img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.preview .readout{display:grid;grid-template-columns:1fr auto;gap:16px;padding:16px 24px;align-items:center}
.split{display:flex;height:12px;border-radius:999px;overflow:hidden;background:var(--sunken)}
.split .a{background:var(--a)} .split .b{background:var(--b)}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;padding:48px 0}
.step{padding:24px}
.step .num{font-family:var(--mono);font-size:14px;line-height:20px;color:var(--accent);font-weight:400}
.step h3{margin-top:8px}
.step p{margin-top:8px}
/* calibration */
.work{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:24px;padding:24px 0}
.video{position:relative;border-radius:var(--r-lg);overflow:hidden;border:1px solid var(--line);background:#000}
.video img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover}
.video svg{position:absolute;inset:0;width:100%;height:100%}
.scrub{display:flex;align-items:center;gap:16px;margin-top:16px}
.scrub .track{flex:1;height:4px;border-radius:999px;background:var(--line-strong);position:relative}
.scrub .knob{position:absolute;left:28%;top:-6px;width:16px;height:16px;border-radius:999px;background:var(--accent)}
.panel{display:flex;flex-direction:column;max-height:720px}
.section{border-bottom:1px solid var(--line);padding:16px 24px}
.section summary{list-style:none;display:flex;justify-content:space-between;align-items:center;font-weight:600;font-size:16px;line-height:24px}
.section .body{margin-top:16px;display:flex;flex-direction:column;gap:12px}
.corner{display:grid;grid-template-columns:24px 1fr;gap:12px;align-items:start}
.corner .n{width:24px;height:24px;border-radius:999px;background:#f2c14e;color:#1d1b17;display:flex;align-items:center;justify-content:center;font-size:12px;line-height:16px;font-weight:600;border:2px solid var(--ok)}
.corner .n.kept{border-color:var(--warn)} .corner .n.miss{border-color:var(--bad)}
.field{display:flex;flex-direction:column;gap:8px}
.select{height:40px;border:1px solid var(--line-strong);border-radius:var(--r);background:var(--surface);padding:0 12px;display:flex;align-items:center;justify-content:space-between;font-size:14px;line-height:20px}
.radio{display:flex;gap:8px;align-items:center;font-size:14px;line-height:20px}
.radio i{width:16px;height:16px;border-radius:999px;border:1px solid var(--line-strong);display:inline-block;flex:none}
.radio i.on{border:5px solid var(--accent)}
.panel-foot{padding:16px 24px;margin-top:auto;border-top:1px solid var(--line)}
/* results */
.verdict{display:grid;grid-template-columns:1.2fr 1fr;gap:0;margin-top:24px}
.verdict .main{padding:32px}
.verdict .side{padding:32px;border-left:1px solid var(--line);display:flex;flex-direction:column;gap:16px}
.bigsplit{display:flex;align-items:baseline;gap:24px;margin-top:16px}
.bigsplit .v{font-family:var(--mono);font-size:40px;line-height:48px}
.legend{display:flex;gap:24px;margin-top:12px;font-size:14px;line-height:20px;flex-wrap:wrap}
.replay{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:24px}
.replay .pane{overflow:hidden}
.replay .head{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 16px;border-bottom:1px solid var(--line);flex-wrap:wrap}
.replay .stage{aspect-ratio:16/10;position:relative;background:var(--sunken)}
.replay .stage img{width:100%;height:100%;object-fit:cover;display:block}
.replay .stage svg{width:100%;height:100%;display:block}
.tabs{display:flex;gap:4px;background:var(--sunken);padding:4px;border-radius:var(--r)}
.tabs span{padding:4px 12px;border-radius:var(--r);font-size:12px;line-height:16px;font-weight:600;color:var(--ink-2)}
.tabs .on{background:var(--surface);color:var(--ink);box-shadow:var(--shadow)}
.timeline{display:flex;align-items:center;gap:16px;padding:16px;border-top:1px solid var(--line)}
.rules{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:24px}
.rule{padding:24px;display:flex;flex-direction:column;gap:12px}
.rule .top{display:flex;justify-content:space-between;align-items:center;gap:12px}
.evidence{margin-top:24px}
.evidence table{width:100%;border-collapse:collapse}
.evidence th{text-align:left;padding:12px 16px;border-bottom:1px solid var(--line)}
.evidence td{padding:12px 16px;border-bottom:1px solid var(--line);font-size:14px;line-height:20px;vertical-align:top}
.collapsed{margin-top:24px;display:flex;flex-direction:column;gap:12px}
.collapsed .row{display:flex;justify-content:space-between;align-items:center;padding:16px 24px}
.sectitle{display:flex;align-items:baseline;gap:12px;margin-top:48px}
.sectitle .no{font-family:var(--mono);color:var(--ink-3);font-size:14px;line-height:20px}
.honest{display:flex;align-items:center;gap:8px;position:absolute;left:12px;bottom:12px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:4px 8px;font-size:12px;line-height:16px}
/* narrow (390) */
@media (max-width: 720px){
  .container{padding:0 16px}
  .nav a.hide{display:none}
  .t-display{font-size:28px;line-height:36px} .t-h1{font-size:24px;line-height:32px} .t-h2{font-size:20px;line-height:28px}
  .hero{grid-template-columns:1fr;gap:32px;padding:32px 0}
  .steps{grid-template-columns:1fr;gap:16px;padding:32px 0}
  .work{grid-template-columns:1fr}
  .panel{max-height:none}
  .verdict{grid-template-columns:1fr} .verdict .side{border-left:0;border-top:1px solid var(--line)}
  .verdict .main,.verdict .side{padding:24px}
  .replay,.rules{grid-template-columns:1fr}
  .stepper ol{gap:12px;overflow:hidden} .stepper li .lbl{display:none} .stepper li.cur .lbl{display:inline}
  .footer .row{flex-direction:column;height:auto;padding:24px 0;align-items:flex-start}
  .evidence .hide-sm{display:none}
  .bigsplit .v{font-size:32px;line-height:40px}
  .scrub .btn{display:none}
}
"""

CORNERS_SVG = """<svg viewBox="0 0 1280 720" aria-hidden="true">
<rect x="0" y="560" width="1280" height="160" fill="rgba(15,14,12,.45)"/>
<text x="24" y="600" fill="#f6f3ec" font-size="26" font-family="sans-serif">your hood: not road</text>
<polygon points="470,520 800,520 700,330 560,330" fill="rgba(242,193,78,.18)" stroke="#f2c14e" stroke-width="3"/>
<g font-family="sans-serif" font-size="22" font-weight="700">
<circle cx="470" cy="520" r="13" fill="#f2c14e" stroke="#2f6b3f" stroke-width="4"/><text x="490" y="508" fill="#fde68a">1</text>
<circle cx="800" cy="520" r="13" fill="#f2c14e" stroke="#2f6b3f" stroke-width="4"/><text x="820" y="508" fill="#fde68a">2</text>
<circle cx="700" cy="330" r="13" fill="#f2c14e" stroke="#2f6b3f" stroke-width="4"/><text x="720" y="318" fill="#fde68a">3</text>
<circle cx="560" cy="330" r="13" fill="#f2c14e" stroke="#c98a00" stroke-width="4"/><text x="580" y="318" fill="#fde68a">4</text>
</g></svg>"""


def topdown() -> str:
    """A schematic top-down stand-in for the replay (the 3D scene itself is redesigned in step 2)."""
    return """<svg viewBox="0 0 400 250" aria-label="Replay stand-in: top-down schematic of the left-turn crash">
<rect width="400" height="250" fill="var(--sunken)"/>
<rect x="160" y="0" width="80" height="250" fill="#5b6066"/><rect x="0" y="85" width="400" height="80" fill="#5b6066"/>
<line x1="200" y1="0" x2="200" y2="85" stroke="#e9c46a" stroke-width="2"/><line x1="200" y1="165" x2="200" y2="250" stroke="#e9c46a" stroke-width="2"/>
<line x1="0" y1="125" x2="160" y2="125" stroke="#e9c46a" stroke-width="2"/><line x1="240" y1="125" x2="400" y2="125" stroke="#e9c46a" stroke-width="2"/>
<path d="M220 250 L220 150" stroke="var(--a)" stroke-width="3" fill="none"/>
<path d="M180 0 L180 60" stroke="var(--b)" stroke-width="3" fill="none" stroke-dasharray="6 5"/>
<path d="M180 60 Q180 120 212 140" stroke="var(--b)" stroke-width="3" fill="none"/>
<rect x="210" y="140" width="20" height="34" rx="3" fill="var(--a)"/><text x="215" y="162" fill="#fff" font-size="12" font-weight="700" font-family="sans-serif">A</text>
<rect x="196" y="128" width="30" height="16" rx="3" fill="var(--b)" transform="rotate(-35 211 136)"/><text x="206" y="140" fill="#fff" font-size="11" font-weight="700" font-family="sans-serif">B</text>
<circle cx="214" cy="141" r="10" fill="none" stroke="#fff" stroke-width="2" stroke-dasharray="3 3"/>
</svg>"""


def fontfaces(d) -> str:
    return "\n".join(
        f"@font-face{{font-family:'{fam}';src:url('fonts/{f}.woff2') format('woff2');font-weight:{w};font-display:swap}}"
        for fam, f, w in d["fonts"]
    )


def topbar(cta: bool = True) -> str:
    return f"""<header class="topbar"><div class="container row">
<span class="brand">CrashLens</span>
<nav class="nav"><a class="hide" href="#">How it works</a><a class="hide" href="#">Sample case</a><a class="hide" href="#">GitHub</a>
{'<a class="btn btn-primary" href="#">Analyze a video</a>' if cta else ''}</nav></div></header>"""


def stepper(cur: int) -> str:
    names = ["Upload", "Impact", "Mark the lane", "Results"]
    items = "".join(
        f'<li class="{"done" if k < cur else "cur" if k == cur else ""}"><span class="n">{"✓" if k < cur else k + 1}</span>'
        f'<span class="lbl">{n}</span></li>'
        for k, n in enumerate(names)
    )
    return f'<nav class="stepper" aria-label="Steps"><div class="container"><ol>{items}</ol></div></nav>'


FOOTER = """<footer class="footer"><div class="container row"><span>© 2026 CrashLens contributors</span>
<nav><a href="#">How it works</a><a href="#">Credits &amp; licenses</a><a href="#">GitHub</a></nav></div></footer>"""


def landing() -> str:
    return f"""{topbar()}
<main class="container">
<section class="hero">
<div>
<p class="t-label">Dashcam crash analysis · Texas traffic law</p>
<h1 class="t-display" style="margin-top:12px">Turn dashcam footage into a measured crash reconstruction, and see which traffic laws apply.</h1>
<p class="t-body muted lede">CrashLens measures both vehicles' speeds, gaps and signal states from your video, rebuilds the crash in 3D, and cites the statute behind every point of the fault split. Analysis runs on your own computer: the video never leaves it.</p>
<div class="ctas"><a class="btn btn-primary btn-lg" href="#">Analyze a dashcam video</a><a class="btn btn-secondary btn-lg" href="#">Explore a sample case</a></div>
<p class="t-small subtle limits">Texas statutes only · two vehicles · one forward-facing camera · an evidence summary, not legal advice.</p>
</div>
<figure class="card preview">
<img src="img/frame-impact.jpg" alt="Frame from the sample case: a car turning left across the camera car's lane"/>
<div class="readout">
<div><p class="t-label">Sample case · left turn</p><p class="t-small" style="margin-top:4px">B failed to yield on a left turn · <span class="mono">§ 545.152</span></p>
<div class="split" style="margin-top:12px" role="img" aria-label="Driver A 9 percent, driver B 91 percent"><span class="a" style="width:9%"></span><span class="b" style="width:91%"></span></div></div>
<div style="text-align:right"><p class="mono t-small"><span style="color:var(--a)">A 9%</span> · <span style="color:var(--b)">B 91%</span></p><p class="t-caption subtle">synthetic sample</p></div>
</div></figure>
</section>
<hr class="hr"/>
<section class="steps" aria-label="How it works">
<div class="card step"><span class="num">01</span><h3 class="t-h3">Upload and confirm the impact</h3><p class="t-small muted">Drop an .mp4 or .mov. CrashLens finds the moment of impact; you confirm it or pick another.</p></div>
<div class="card step"><span class="num">02</span><h3 class="t-h3">Mark your lane</h3><p class="t-small muted">Place four corners on your lane's painted lines. That calibrates distances, speeds and positions.</p></div>
<div class="card step"><span class="num">03</span><h3 class="t-h3">Review, then dispute</h3><p class="t-small muted">See the replay, the rules that applied and why. Correct any measured fact and the verdict recomputes.</p></div>
</section>
</main>{FOOTER}"""


def calibration() -> str:
    return f"""{topbar(False)}{stepper(2)}
<main class="container">
<div style="display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-top:24px;flex-wrap:wrap">
<h1 class="t-h2">Mark your lane, then pick the other vehicle</h1><span class="t-small subtle">Case <span class="mono">16fbfe3c1bdd</span></span></div>
<div class="work">
<div>
<div class="video"><img src="img/frame-early.jpg" alt="Frame 20 of the sample clip"/>{CORNERS_SVG}</div>
<div class="scrub"><span class="t-small subtle">Frame</span><div class="track"><span class="knob"></span></div><span class="mono t-small">20 · 2.0 s</span>
<a class="btn btn-secondary" href="#">First</a><a class="btn btn-secondary" href="#">Impact</a></div>
</div>
<aside class="card panel" aria-label="Calibration settings">
<details class="section" open><summary>Lane lines <span class="badge badge-warn">3 of 4 on paint</span></summary><div class="body">
<div class="corner"><span class="n">1</span><div class="t-small"><b>Near-left</b> <span style="color:var(--ok)">On the paint</span></div></div>
<div class="corner"><span class="n">2</span><div class="t-small"><b>Near-right</b> <span style="color:var(--ok)">On the paint</span></div></div>
<div class="corner"><span class="n">3</span><div class="t-small"><b>Far-right</b> <span style="color:var(--ok)">On the paint</span></div></div>
<div class="corner"><span class="n kept">4</span><div class="t-small"><b>Far-left</b> <span style="color:var(--warn)">Kept your click</span><br/><span class="subtle">Not on detected paint. Counts half as much as a corner on the paint.</span> <a class="btn-ghost" href="#">Undo</a></div></div>
</div></details>
<details class="section" open><summary>Road setup</summary><div class="body">
<div class="field"><span class="t-small muted">The left line of your lane is</span>
<span class="radio"><i class="on"></i>the centre line (traffic beyond it comes the other way)</span><span class="radio"><i></i>a lane line (traffic beyond it goes your way)</span></div>
<div class="field"><span class="t-small muted">Lane width</span><span class="select">US highway or arterial, 12 ft (3.66 m) <span class="subtle">▾</span></span></div>
</div></details>
<details class="section" open><summary>Other vehicle (B) <span class="badge badge-ok">Suggested</span></summary><div class="body">
<p class="t-small muted">The only vehicle approaching yours. Confirm it, or tap another vehicle.</p></div></details>
<div class="panel-foot"><a class="btn btn-primary btn-lg" style="width:100%" href="#">Reconstruct the crash</a></div>
</aside></div></main>"""


def results() -> str:
    return f"""{topbar()}{stepper(3)}
<main class="container">
<div style="display:flex;justify-content:space-between;align-items:baseline;gap:16px;margin-top:32px;flex-wrap:wrap">
<h1 class="t-h1">Left turn at a signalised intersection</h1><span class="t-small subtle">Case <span class="mono">demo-left-turn</span> · synthetic sample</span></div>
<section class="card verdict" aria-label="Fault split">
<div class="main">
<p class="t-label">Fault split</p>
<p class="t-h2" style="margin-top:8px">B is likely primarily responsible</p>
<div class="bigsplit"><span class="v" style="color:var(--a)">A 9%</span><span class="v" style="color:var(--b)">B 91%</span></div>
<div class="split" style="margin-top:16px" role="img" aria-label="Driver A 9 percent, driver B 91 percent"><span class="a" style="width:9%"></span><span class="b" style="width:91%"></span></div>
<div class="legend"><span><span class="dot" style="background:var(--a)"></span> A · you (camera car)</span><span><span class="dot" style="background:var(--b)"></span> B · other vehicle</span></div>
<p class="t-small subtle" style="margin-top:12px">Range when each fact is moved by its measurement error: A <span class="mono">7–11%</span>, B <span class="mono">89–93%</span>.</p>
</div>
<div class="side">
<span class="badge badge-ok" style="align-self:flex-start">Normal confidence</span>
<p class="t-small">At 9% responsibility, you could recover about 91% of your damages. At over 50%, you would recover nothing. <span class="mono subtle">Tex. Civ. Prac. &amp; Rem. Code § 33.001</span></p>
<p class="t-small muted">Speeds just before impact: A <span class="mono">41 mph</span> (measured), B <span class="mono">7 mph</span> (measured).</p>
<p class="t-caption subtle">An evidence summary, not legal advice or an official fault determination.</p>
</div></section>
<div class="sectitle"><span class="no">02</span><h2 class="t-h2">Replay and the original video</h2></div>
<section class="replay">
<div class="card pane"><div class="head"><span class="t-small"><b>Replay</b></span><span class="tabs"><span class="on">Top-down</span><span>Driver A</span><span>Driver B</span><span>Orbit</span></span></div>
<div class="stage">{topdown()}<span class="honest">Reconstruction, not a recording · <a href="#">How it works</a></span></div>
<div class="timeline"><a class="btn btn-secondary" href="#">Play</a><div class="scrub" style="margin:0;flex:1"><div class="track"><span class="knob" style="left:62%"></span></div></div><span class="mono t-small">4.70 s</span></div></div>
<div class="card pane"><div class="head"><span class="t-small"><b>Original video</b> (the evidence)</span><span class="t-caption subtle mono">SHA-256 9f2c4b…</span></div>
<div class="stage"><img src="img/frame-impact.jpg" alt="The original video just before the impact"/></div>
<div class="timeline"><span class="t-small subtle">Kept in step with the replay. Solid path: measured. Dashed: filled in or assumed.</span></div></div>
</section>
<div class="sectitle"><span class="no">03</span><h2 class="t-h2">Why: the rules that applied</h2></div>
<section class="rules">
<article class="card rule"><div class="top"><span class="badge chip-b">B</span><span class="mono t-small subtle">Tex. Transp. Code § 545.152</span></div>
<h3 class="t-h3">Failed to yield on a left turn</h3><p class="t-body muted">B turned left while A was 2.6 s away, close enough to be an immediate hazard.</p>
<p class="t-small subtle">From: B's left turn (74°, 92% sure) · time until A arrived 2.6 s (85% sure)</p>
<div style="display:flex;gap:8px;flex-wrap:wrap"><a class="btn btn-secondary" href="#">Jump to the moment</a><a class="btn btn-ghost" href="#">Dispute a fact</a></div></article>
<article class="card rule"><div class="top"><span class="badge chip-a">A</span><span class="mono t-small subtle">Tex. Transp. Code § 545.351</span></div>
<h3 class="t-h3">Unsafe speed</h3><p class="t-body muted">A was travelling 6 mph over the 35 mph limit.</p>
<p class="t-small subtle">From: A's speed 41 mph against a posted 35 mph (90% sure)</p>
<div style="display:flex;gap:8px;flex-wrap:wrap"><a class="btn btn-secondary" href="#">Jump to the moment</a><a class="btn btn-ghost" href="#">Dispute a fact</a></div></article>
</section>
<div class="sectitle"><span class="no">04</span><h2 class="t-h2">What the evidence shows</h2></div>
<section class="card evidence"><table>
<thead><tr><th class="t-label">Driver</th><th class="t-label">Measured</th><th class="t-label hide-sm">How sure</th></tr></thead>
<tbody>
<tr><td><span class="badge chip-b">B</span></td><td>B's light was green when B entered the intersection.</td><td class="mono hide-sm">80%</td></tr>
<tr><td><span class="badge chip-a">A</span></td><td>A couldn't have stopped in time: stopping from 41 mph takes about 52 m, and the gap was 48 m.</td><td class="mono hide-sm">70%</td></tr>
<tr><td><span class="badge chip-a">A</span></td><td>The crash was an angle impact: A's front hit B's right side, closing at 29 mph.</td><td class="mono hide-sm">90%</td></tr>
</tbody></table></section>
<section class="collapsed">
<div class="card row"><span class="t-h3">How reliable the rebuilt scene is</span><span class="subtle">Show ▸</span></div>
<div class="card row"><span class="t-h3">Technical details</span><span class="subtle">Show ▸</span></div>
</section>
</main>{FOOTER}"""


def page(key: str) -> str:
    d = DIRECTIONS[key]
    css_vars = ":root{" + ";".join(f"{k}:{v}" for k, v in d["vars"].items()) + "}"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{d['title']}</title><style>{fontfaces(d)}{css_vars}{CSS}</style></head>
<body><div id="s-landing">{landing()}</div><div id="s-calibration">{calibration()}</div><div id="s-results">{results()}</div>
<script>const s=new URLSearchParams(location.search).get('screen')||'landing';for(const k of ['landing','calibration','results'])document.getElementById('s-'+k).hidden=k!==s;</script>
</body></html>"""


def main() -> None:
    for key in DIRECTIONS:
        (HERE / f"direction-{key}.html").write_text(page(key))
        print("wrote", HERE / f"direction-{key}.html")


if __name__ == "__main__":
    main()
