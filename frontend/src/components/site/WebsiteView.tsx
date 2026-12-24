/* eslint-disable @typescript-eslint/no-explicit-any */
// Generated from the approved mockup (docs/redesign/kit/mockup) by a converter, then edited by hand.
import { Fragment } from 'react'

export function WebsiteView({ v }: { v: any }) {
  return (
    <>
<div style={{ position: 'relative', overflow: 'hidden', background: '#0B0C0B', color: '#E8EBE5', fontFamily: 'Geist Variable, Inter, \'Helvetica Neue\', sans-serif', fontSize: '19px', lineHeight: '1.6', WebkitFontSmoothing: 'antialiased' }}>
<div className="rail" aria-hidden="true" style={{ position: 'absolute', right: '22px', top: '0', bottom: '0', width: '26px', borderLeft: '1px solid #262B27', borderRight: '1px solid #262B27', background: 'repeating-linear-gradient(180deg,#4F3E1C 0 22px,transparent 22px 44px) 50% 0/1px 100% no-repeat' }}><svg className="rcar" width="12" height="28" viewBox="0 0 12 28" style={{ position: 'absolute', left: '7px', top: '1%' }}><rect width="12" height="28" rx="2.5" fill="#E8EBE5" /><path d="M2 8H10M2 20H10" stroke="#0B0C0B" strokeWidth="2.4" /></svg></div>
<div style={{ maxWidth: '1200px', margin: '0 auto', padding: '0 20px', boxSizing: 'content-box' }}>
<header style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '24px', height: '88px' }}>
<a href={v.homeHref} style={{ display: 'flex', alignItems: 'center', gap: '12px', color: '#E8EBE5', fontSize: '21px', fontWeight: '600', letterSpacing: '-0.02em' }}>
<svg aria-hidden="true" width="32" height="32" viewBox="0 0 34 34" fill="none"><path d="M2 10V2h8M24 2h8v8M32 24v8h-8M10 32H2v-8" stroke="#E8EBE5" strokeWidth="2" /><path d="M9 21h16M17 9v16" stroke="#F0A532" strokeWidth="2" /></svg>
CrashLens</a>
<nav className="nav" aria-label="Main" style={{ display: 'flex', alignItems: 'center', gap: '30px', fontSize: '15px', fontWeight: '500' }}>
<a href="#clip" style={{ lineHeight: '44px' }}>Samples</a>
<a href="#trials" style={{ lineHeight: '44px' }}>Results</a>
<a href="https://github.com/sidammanur/CrashLens" style={{ lineHeight: '44px' }}>GitHub</a>
<a className="pill" href={v.analyzeHref} style={{ padding: '0 18px', lineHeight: '44px', borderRadius: '6px', background: '#E8EBE5', color: '#0B0C0B' }}>Analyze a video</a>
</nav>
</header>
<section id="top" style={{ paddingTop: '30px' }}>
<div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', justifyContent: 'space-between', gap: '28px 40px' }}>
<h1 style={{ flex: '1 1 auto', margin: '0', fontFamily: '\'Source Serif 4 Variable\', Georgia, serif', fontWeight: '350', fontSize: 'clamp(50px, 7.4vw, 106px)', lineHeight: '0.98', letterSpacing: '-0.035em' }}>Dashcam footage,<br /><span style={{ color: '#F0A532' }}>quantified</span></h1>
<div style={{ flex: '0 1 370px', paddingBottom: '8px' }}>
<p style={{ margin: '0', lineHeight: '1.5', color: '#A9B1AA' }}>How far apart the cars were, how fast they were going, and who had to yield.</p>
<button type="button" onClick={v.replay} style={{ display: 'inline-flex', alignItems: 'center', gap: '11px', minHeight: '46px', marginTop: '20px', padding: '0 20px 0 17px', border: '1px solid #F0A532', borderRadius: '6px', background: 'transparent', color: '#F5B955', font: '500 16px Geist Variable, Inter, sans-serif', cursor: 'pointer' }}><svg aria-hidden="true" width="12" height="14" viewBox="0 0 12 14"><path d="M0 0L12 7L0 14Z" fill="#F0A532" /></svg>{v.replayLabel}</button>
</div>
</div>
<div className="stagebox" style={{ position: 'relative', height: '556px', marginTop: '14px' }}>
<div className="stage" style={{ position: 'absolute', left: '0', top: '0', width: '1200px', height: '556px' }}>
<div className="cam" style={{ position: 'absolute', left: '0', top: '0', width: '288px', transform: `translateX(${v.viewX}px)`, opacity: v.viewOpacity }}>
<div style={{ position: 'relative', border: '1px solid #5B625C' }}><img src={v.heroFrame} alt={v.heroAlt} style={{ display: 'block', width: '100%', aspectRatio: '16 / 9' }} /><div aria-hidden="true" style={{ position: 'absolute', left: `${v.hb.x}%`, top: `${v.hb.y}%`, width: `${v.hb.w}%`, height: `${v.hb.h}%`, border: '1.5px solid #F0A532', opacity: v.hb.o }}></div></div>
<div style={{ marginTop: '5px', fontFamily: 'Geist Mono Variable, monospace', fontSize: '12px', lineHeight: '18px', color: '#8B948C' }}>{v.viewLabel}</div>
</div>
<div className="scene" style={{ position: 'absolute', left: '0', top: '54px', width: '1200px', height: '400px' }}>
<svg aria-hidden="true" width="1200" height="400" viewBox="0 0 1200 400" fill="none" style={{ position: 'absolute', left: '0', top: '0', overflow: 'visible' }}>
<rect x="-1400" y="165" width="4000" height="70" fill="#141614" />
<rect x="925" y="20" width="70" height="360" fill="#141614" />
<path d="M-1400 165H925M995 165H2600M-1400 235H925M995 235H2600M925 20V165M925 235V380M995 20V165M995 235V380" stroke="#4A514B" />
<path d="M-1400 200H886M1034 200H2600M960 20V126M960 274V380" stroke="#8A6A2C" strokeWidth="1.5" strokeDasharray="19 19" />
<path d="M906 168V232M1014 168V232M928 146H992M928 254H992" stroke="#454C46" strokeWidth="14" strokeDasharray="5 5" />
<path d="M889 201V234M1031 166V199M926 129H959M961 271H994" stroke="#7B847C" strokeWidth="3" />
<g fill="#111311" stroke="#2A302B"><rect x="800" y="24" width="88" height="102" /><rect x="1032" y="24" width="88" height="54" /><rect x="1032" y="90" width="88" height="36" /><rect x="800" y="274" width="50" height="102" /><rect x="862" y="274" width="30" height="48" /><rect x="1030" y="274" width="90" height="102" /></g>
<path d={v.aTrail} stroke="#E8EBE5" strokeOpacity="0.35" strokeWidth="1.5" />
<path d="M1161 170L1152 170L1143 170L1133 171L1124 172L1114 172L1105 173L1096 174L1087 174L1079 175L1071 175L1063 176L1056 177L1049 177L1042 178L1036 179L1030 180L1024 180L1018 181L1013 182L1009 183L1004 185L1000 186L996 187L993 189L989 191L986 193L982 195L979 197L976 200L973 202L969 205L966 208" stroke="#F0A532" strokeOpacity="0.75" strokeWidth="1.5" strokeDasharray="4 4" />
<g opacity={v.dimO}><path d="M930 211L942 223M942 211L930 223" stroke={v.tone} strokeWidth="2" /><path d={v.dimPath} stroke={v.tone} /></g>
<circle cx="944" cy="214" r={v.hitR} stroke="#F0766A" strokeWidth="2" opacity={v.hitO} />
<path d={v.leader} stroke="#5B625C" strokeDasharray="2 4" className="wide" />
<g transform={v.bT}><rect x="-23" y="-9" width="46" height="18" rx="3" fill="#B8791B" stroke="#F0A532" /><path d="M-9 -6V6M10 -6V6" stroke="#0B0C0B" strokeWidth="3" /></g>
<g transform={v.aT}><rect x="-21.5" y="-8.5" width="43" height="17" rx="3" fill="#D7DBD4" stroke="#FFFFFF" /><path d="M-10 -6V6M9 -6V6" stroke="#0B0C0B" strokeWidth="3" /><path d="M-30 -5L-35 0L-30 5M30 -5L35 0L30 5" stroke="#F0A532" strokeWidth="1.5" opacity={v.dimO} /></g>
</svg>
<div className="wide" data-testid="gap-feet" style={{ position: 'absolute', left: `${v.feetX}px`, top: '268px', transform: 'translateX(-100%)', whiteSpace: 'nowrap', fontFamily: 'Geist Mono Variable, monospace', fontSize: '13px', lineHeight: '20px', color: '#A9B1AA', opacity: v.dimO }}>{v.feet} ft at {v.mph} mph</div>
<input className="gap wide" aria-label="Time gap between the cars" type="range" min="0.5" max="4" step="0.01" value={v.gap} onChange={v.move} aria-valuetext={v.spoken} style={{ position: 'absolute', left: '152px', top: '182px', width: '715px', height: '70px' }} />
</div>
<p className="wide" style={{ position: 'absolute', left: '0', top: '358px', width: '380px', margin: '0', fontSize: '16px', lineHeight: '25px', color: '#A9B1AA' }}>Drag the white car.</p>
<div className="read" aria-live="off" style={{ position: 'absolute', left: '760px', top: '442px', width: '400px', textAlign: 'center' }}>
<div style={{ fontSize: '14px', lineHeight: '20px', color: '#8B948C' }}>{v.readLabel}</div>
{v.live
  ? <div data-testid="hero-speeds" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', columnGap: '28px', fontFamily: 'Geist Mono Variable, monospace', fontSize: '32px', fontWeight: '500', lineHeight: '44px', whiteSpace: 'nowrap' }}><span style={{ justifySelf: 'end', color: '#E8EBE5' }}>{v.readA}</span><span style={{ justifySelf: 'start', color: '#F5B955' }}>{v.readB}</span></div>
  : <div style={{ fontFamily: 'Geist Mono Variable, monospace', fontSize: '32px', fontWeight: '500', lineHeight: '44px', color: v.tone }}>{v.readValue}</div>}
<div style={{ fontSize: '16px', lineHeight: '24px' }}>{v.verdict}</div>
<div style={{ fontSize: '14px', lineHeight: '22px', color: '#A9B1AA' }}>{v.detail}</div>
</div>
<label className="phone" style={{ marginTop: '14px', fontSize: '15px', color: '#A9B1AA', textAlign: 'center' }}>Drag the white car<input className="lane" type="range" min="0.5" max="4" step="0.01" value={v.gap} onChange={v.move} aria-valuetext={v.spoken} style={{ display: 'block', width: '100%' }} /></label>
</div>
</div>
</section>
<section id="ruler" style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '36px 64px', marginTop: '60px', padding: '96px 0', background: 'repeating-linear-gradient(90deg,#6E5524 0 30px,transparent 30px 60px) 0 0/100% 2px no-repeat' }}>
<div style={{ flex: '1 1 300px', maxWidth: '400px' }}>
<h2 style={{ margin: '0', fontFamily: '\'Source Serif 4 Variable\', Georgia, serif', fontWeight: '400', fontSize: '42px', lineHeight: '1.12', letterSpacing: '-0.02em' }}>Measuring from<br />the lane</h2>
<p style={{ margin: '20px 0 0', color: '#A9B1AA' }}>We know roughly how wide a lane is, so the road works like a ruler. The farther out you go, the worse it gets.</p>
<p style={{ margin: '28px 0 0', fontFamily: 'Geist Mono Variable, monospace', fontSize: '32px', fontWeight: '500', lineHeight: '40px', color: '#F5B955' }}>{v.rulerFt} ft out</p>
<p style={{ margin: '4px 0 0', color: '#A9B1AA' }}>One pixel off is <span style={{ color: '#E8EBE5' }}>{v.pxCost}</span> off.</p>
</div>
<div style={{ flex: '999 1 340px', minWidth: '0' }}>
<div onMouseMove={v.hoverRuler} style={{ position: 'relative', border: '1px solid #3A403B', cursor: 'crosshair' }}>
<img src={v.rulerFrame} alt="Dashcam view of the road, with distances marked on the lane" style={{ display: 'block', width: '100%', aspectRatio: '16 / 9' }} />
<svg aria-hidden="true" viewBox="0 0 960 540" fill="none" style={{ position: 'absolute', inset: '0', width: '100%', height: '100%' }}><path d={v.lanePoly} fill="#F0A532" fillOpacity="0.1" stroke="#F0A532" strokeOpacity="0.7" /><path d={v.laneTicks} stroke="#F0A532" strokeOpacity="0.45" /><path d={v.bar} stroke="#FFD892" strokeWidth="3" /></svg>
</div>
<input className="lane" aria-label="Distance up the lane" type="range" min="6" max="100" step="1" value={v.rulerFt} onChange={v.moveRuler} style={{ display: 'block', width: '100%', marginTop: '4px' }} />
</div>
</section>
<section id="clip" style={{ padding: '96px 0', background: 'repeating-linear-gradient(90deg,#6E5524 0 30px,transparent 30px 60px) 0 0/100% 2px no-repeat' }}>
<div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'flex-end', gap: '14px 40px' }}>
<h2 style={{ margin: '0', maxWidth: '740px', fontFamily: '\'Source Serif 4 Variable\', Georgia, serif', fontWeight: '400', fontSize: '42px', lineHeight: '1.12', letterSpacing: '-0.02em' }}>Frame by frame</h2>
<a href={v.samplesHref} style={{ lineHeight: '44px', fontWeight: '500', color: '#E8EBE5' }}>{v.samplesLink} →</a>
</div>
<div style={{ display: 'flex', flexWrap: 'wrap', gap: '28px 32px', marginTop: '34px' }}>
<div style={{ flex: '999 1 340px', minWidth: '0' }}>
<div style={{ position: 'relative', border: '1px solid #3A403B' }}>
<img src={v.clipFrame} alt="Dashcam clip at the chosen moment" style={{ display: 'block', width: '100%', aspectRatio: '16 / 9' }} />
<div aria-hidden="true" style={{ position: 'absolute', left: `${v.cb.x}%`, top: `${v.cb.y}%`, width: `${v.cb.w}%`, height: `${v.cb.h}%`, border: '2px solid #F0A532', opacity: v.cb.o }}></div>
<div style={{ position: 'absolute', left: `${v.cb.x}%`, top: `${v.cb.b}%`, marginTop: '6px', padding: '2px 8px', background: '#0B0C0B', color: '#F5B955', fontFamily: 'Geist Mono Variable, monospace', fontSize: '13px', lineHeight: '20px', opacity: v.cb.o }}>B {v.clipB} mph</div>
</div>
<input className="lane" aria-label="Time in the clip" type="range" min="1" max="4.8" step="0.1" value={v.clipT} onChange={v.scrub} aria-valuetext={v.clipSpoken} style={{ display: 'block', width: '100%', marginTop: '4px' }} />
<p style={{ margin: '2px 0 0', fontSize: '15px', lineHeight: '24px', color: '#A9B1AA' }}>Rendered footage, so there’s a right answer to check against.</p>
</div>
<div style={{ flex: '1 1 300px', maxWidth: '420px' }}>
<div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'Geist Mono Variable, monospace', fontSize: '15px', lineHeight: '24px' }}><span>{v.clipClock} s</span><span>A {v.clipA} mph</span><span style={{ color: '#F5B955' }}>{v.clipBText}</span></div>
<svg role="img" aria-label={v.speedLabel} viewBox="0 0 380 330" style={{ display: 'block', width: '100%', marginTop: '14px', overflow: 'visible' }}>
<path d="M0 300H380M0 240H380M0 180H380M0 120H380M0 60H380" stroke="#262B27" />
<path d={v.aPath} fill="none" stroke="#E8EBE5" strokeWidth="2.5" />
<path d={v.bAssumedPath} fill="none" stroke="#F0A532" strokeWidth="2" strokeOpacity="0.5" strokeDasharray="3 5" />
<path d={v.bPath} fill="none" stroke="#F0A532" strokeWidth="2.5" />
<path d={v.playhead} stroke="#A9B1AA" />
<circle cx={v.px} cy={v.pa} r="5" fill="#E8EBE5" /><circle cx={v.px} cy={v.pb} r="5" fill="#F0A532" />
<g fill="#8B948C" fontFamily="Geist Mono Variable, monospace" fontSize="12"><text x="0" y="78">40 mph</text><text x="0" y="197">20</text><text x="0" y="322">1 s</text><text x="380" y="322" textAnchor="end">4.8 s</text></g>
</svg>
<p style={{ margin: '12px 0 0', fontSize: '15px', lineHeight: '24px', color: '#A9B1AA' }}>Dotted until it finds car B.</p>
</div>
</div>
</section>
<section id="trials" style={{ padding: '96px 0', background: 'repeating-linear-gradient(90deg,#6E5524 0 30px,transparent 30px 60px) 0 0/100% 2px no-repeat' }}>
<div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'flex-end', gap: '18px 56px' }}>
<h2 style={{ flex: '1 1 340px', margin: '0', maxWidth: '640px', fontFamily: '\'Source Serif 4 Variable\', Georgia, serif', fontWeight: '400', fontSize: '42px', lineHeight: '1.12', letterSpacing: '-0.02em' }}>Wrong driver, <span style={{ color: '#F0766A' }}>6 times</span> in 3,200</h2>
<p style={{ flex: '0 1 430px', margin: '0', fontSize: '17px', lineHeight: '1.55', color: '#A9B1AA' }}>16 simulated crashes, 200 runs each, with the measurements nudged around every time. White is right, red is wrong, gray is no verdict. Rear-ends and lane changes mostly come back gray.</p>
</div>
<div style={{ display: 'flex', flexDirection: 'column', gap: '9px', marginTop: '38px' }}>
{v.trials.map((r: any, rIndex: number) => (<Fragment key={rIndex}>
<div className="trial" style={{ display: 'grid', gridTemplateColumns: '250px minmax(0, 1fr) 36px', gap: '2px 18px', alignItems: 'center', fontSize: '14px', lineHeight: '20px' }}><span style={{ color: '#C5CCC5' }}>{r.n}</span><span className="bar" aria-hidden="true" style={{ display: 'flex', height: '20px' }}><span style={r.s1}></span><span style={r.s2}></span><span style={r.s3}></span></span><span style={{ textAlign: 'right', fontFamily: 'Geist Mono Variable, monospace', fontSize: '13px', color: r.c }}>{r.k}</span></div>
</Fragment>))}
</div>
<a href={v.resultsHref} style={{ display: 'inline-block', marginTop: '28px', lineHeight: '44px', fontWeight: '500', color: '#E8EBE5' }}>All the results →</a>
</section>
{!v.local && <section id="run" style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center', gap: '30px 56px', padding: '96px 0 104px', background: 'repeating-linear-gradient(90deg,#6E5524 0 30px,transparent 30px 60px) 0 0/100% 2px no-repeat' }}>
<div style={{ flex: '1 1 320px', maxWidth: '470px' }}>
<h2 style={{ margin: '0', fontFamily: '\'Source Serif 4 Variable\', Georgia, serif', fontWeight: '400', fontSize: '42px', lineHeight: '1.12', letterSpacing: '-0.02em' }}>Run it yourself</h2>
<p style={{ margin: '18px 0 0', color: '#A9B1AA' }}>Your clip never leaves your computer.</p>
</div>
<pre style={{ flex: '0 1 600px', minWidth: '0', boxSizing: 'border-box', margin: '0', padding: '24px 26px', overflowX: 'auto', border: '1px solid #3A403B', borderRadius: '6px', background: '#101210', fontFamily: 'Geist Mono Variable, monospace', fontSize: '15px', lineHeight: '27px', color: '#E8EBE5' }}><span style={{ color: '#F0A532' }}>$</span> git clone https://github.com/sidammanur/CrashLens.git{'\n'}<span style={{ color: '#F0A532' }}>$</span> cd CrashLens{'\n'}<span style={{ color: '#F0A532' }}>$</span> make setup{'\n'}<span style={{ color: '#F0A532' }}>$</span> make dev{'\n'}{'\n'}<span style={{ color: '#8B948C' }}>then open localhost:5173</span></pre>
</section>}
<footer style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between', gap: '4px 28px', padding: '22px 0 34px', borderTop: '1px solid #262B27', fontSize: '14px', color: '#8B948C' }}>
<span style={{ lineHeight: '44px' }}>Not legal advice</span>
<span style={{ display: 'flex', gap: '28px' }}><a href="https://github.com/sidammanur/CrashLens" style={{ lineHeight: '44px' }}>GitHub</a><a href={v.creditsHref} style={{ lineHeight: '44px' }}>Credits</a><a href={v.licenseHref} style={{ lineHeight: '44px' }}>License</a></span>
</footer>
</div>
</div>
</>
  )
}
