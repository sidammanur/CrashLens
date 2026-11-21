# Evaluation - Iteration 001 (code-only + live API; no browser)

Evidence: pytest 30 passed; vitest 22 passed; `npm run build` green (1.15 MB bundle warning). Live API on a temp
CRASHLENS_DATA_DIR: baseline B 90.97 / A 9.03 (left_turn_yield 0.68 on B, unsafe_speed 0.0675 on A, failed_to_avoid
absent); user_word -> contested, F4 0.56, B 86.9; photo -> contested, 0.24, B 74.0; second_video -> flipped, F4 0.9,
A 100% (recovery 0, barred); bad evidence_type 422; unknown fact 404; unknown case 404; unknown/wrong-typed value
422; traversal id 404; DELETE -> 91/9 and disputes list empty. backend/data was never created. Server stopped.

| Criterion | Weight | Score |
|---|---|---|
| Functionality | 0.40 | 8 |
| Spec fidelity (fault engine) | 0.25 | 8.5 |
| Craft | 0.20 | 7.5 |
| Design / UX | 0.15 | 7 |

**Weighted total: 7.9**  (PASS, threshold 7.0)

3D coordinate math (reasoned): toThree(x,y)=(x,0,-y). rotation.y=θ sends local +x to (cosθ,0,-sinθ), which is
toThree of the scene heading vector (cosθ,sinθ). Cars (A heading +π/2 = north = -z; B -π/2 = south), trails,
impact marker, signals, stop lines, and driver cameras (look target uses the same mapping) are all consistent.
Top-down camera up=(0,0,-1) puts north up the screen. Uncertainty plane rotated -π/2 inside the yawed group
correctly yields length along heading. Correct, with the signal-facing exception below.

## Defects (most severe first)

1. frontend/src/components/Signal.tsx:20 — `faces` (types.ts:27) is ignored; lamps are always on local +z (three) =
   scene south. L1 (faces A, northbound from the south) is right; L2 (faces B, southbound from the north) shows
   its housing back to B and to Driver-B camera, so B's signal looks dead/dark in the demo. — rotate the group by
   `rotation.y` so the lamp normal points toward the approaching driver (e.g. derive from `faces` or from pole->stop line).
2. frontend/src/components/DisputeDialog.tsx:155 — hint says evidence must beat "the current {conf}%" but the backend
   compares against the ORIGINAL pre-contest confidence (disputes.py `base_conf`). After the user_word dispute the
   dialog shows 56% (and 24% after photo) so it implies photo/witness could flip, yet photo (0.7) cannot beat 0.8.
   Misleading on the exact demo path. — show the flip threshold explicitly (needs original confidence, e.g. expose
   `fact.alternative`/original conf in Fact or Verdict) and mark which evidence options would flip.
3. frontend/src/components/Trails.tsx:18 — drei `<Line>` receives a new points array with changing length every
   frame during playback; drei rebuilds the LineGeometry each time (allocation/GPU churn, possible leak and
   jitter). Not verifiable without a browser. — preallocate full-path Line and animate `geometry.instanceCount`/
   drawRange, or render settled segment memoized + 2-point live segment.
4. frontend/src/components/ReplayCanvas.tsx:46 and Timeline.tsx:61 — `role="radio"` groups have no arrow-key
   roving/tabindex management, so ARIA radio semantics are promised but not delivered (every radio is a tab stop,
   arrows do nothing). — use roving tabindex + arrow handlers, or drop to `aria-pressed` toggle buttons.
5. frontend/src/components/DisputeDialog.tsx:122 — backdrop `onMouseDown` closes the dialog and discards the draft
   (a drag-select that ends on the backdrop loses input); and :81 focus restore targets the Dispute button that
   unmounts when the rule stops firing (focus lost to body after the flip). — close on click only when mousedown
   and mouseup both hit the backdrop; fall back to focusing the dispute log/split section.
6. frontend/src/components/ReplayCanvas.tsx:19 — no WebGL-unavailable fallback or error boundary; a context failure
   blanks the whole results page, the spec's "never cut" feature. — wrap Canvas in an error boundary with a message.
7. backend/crashlens/store.py:17 vs db.py:34 — DATA_DIR frozen at import in store.py but env re-read per call in
   db.py; two sources of truth for the data dir. — one helper.
8. backend/crashlens/verdicts.py:57-82 — submit() reads prior disputes, then inserts; concurrent POSTs can log a
   stale old_split/outcome. Low impact for a demo. — wrap in a transaction / lock.
9. backend/crashlens/fault/engine.py:~150 — barred recovery text diverges from spec's template sentence (acceptable,
   but note); uncertainty rerun shifts rule-level confidence rather than per-fact (equivalent for min-confidence).
   No action needed beyond awareness.
10. Bundle 1.15 MB single chunk — lazy-load ReplayCanvas via `React.lazy`.
11. Optional-condition rule (accepted design) is correctly implemented; the `fact_ids` including F4 on the card
    even when undisputed is a sensible deviation and is noted.

## Not verified
Actual rendering (no browser): lamp visibility, line smoothness, label overlap, 1024px layout, tween visuals.
Scores for Design/UX are from code reading only.
