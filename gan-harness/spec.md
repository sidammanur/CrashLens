# Slice 1 — Sample case → verdict → live dispute

Source of truth: `CrashLensPlan.pdf` (Steps 4, 5.1, 6 and "Frontend and 3D viewer").
Scaffold (Slice 0) already exists — read it first and build on it, do not restructure it:
`backend/crashlens/{schemas,store,api}.py`, `backend/fixtures/demo-left-turn/{scene,facts,case}.json`,
`frontend/src/{types,api,App}.tsx?`. Contracts in `schemas.py` and `types.ts` are LOCKED: you may
ADD models (Verdict etc.) but must not rename/remove existing fields. Keep both files in sync.

**Out of scope for this slice** (later slices): video upload/hashing, frame extraction, YOLO,
homography, Kalman, LLM narrative (`narrative` stays `null`), PDF report, Calibrate button,
Kenney glTF models (use simple box geometry).

**Never cut:** the 3D replay, rule cards with statutes, the live dispute.

## Environments
- Backend: `backend/.venv` (Python 3.11). Run: `backend/.venv/bin/uvicorn crashlens.api:app --app-dir backend --port 8000`.
  Tests: `cd backend && .venv/bin/pytest -q`. Add deps to `backend/requirements.txt` with pinned versions.
- Frontend: `cd frontend && npm run dev` (port 5173, proxies `/api/*` → `:8000`). Tests: `npm test`. Build: `npm run build` (must pass `tsc -b`).
  Installed: three 0.170, @react-three/fiber 9, @react-three/drei 10, zustand 5, tailwind 3, vitest 3, RTL 16.
- **Do NOT git commit.** Commits are made by the orchestrator after review.

## B1. Rules file — `backend/crashlens/fault/rules.yaml`
Rules are evaluated once per driver `d ∈ {A,B}`; `other` is the other driver. A condition
references the fact of a given `type` whose `actor` is `d` (default) or `other` (`actor: other`).
Condition ops: `exists`, `eq`, `ne`, `lt`, `lte`, `gt`, `gte` on `value.<field>`.
`optional: true` ⇒ if the fact is absent the condition passes and contributes no confidence.
Groups: `all:` / `any:` (nestable). Each rule has: `id, title, statute, statute_url, primary (bool),
weight (number) or weight_formula, causation (k), when, explain`.

| id | statute | primary | weight | k | fires when (for driver d) |
|---|---|---|---|---|---|
| red_light | Tex. Transp. Code § 544.007 | yes | 0.90 | 1.0 | `signal_state_at_entry.signal_state == "red"` |
| stop_sign | § 545.153 | yes | 0.85 | 1.0 | `stopped_at_stop_sign.stopped == false` |
| left_turn_yield | § 545.152 | yes | 0.80 | 1.0 | `turning_left` exists AND `oncoming_ttc_s.ttc_s < 4.0` AND (optional) `signal_state_at_entry.signal_state != "green_arrow"` |
| follow_too_close | § 545.062 | yes | 0.80 | 1.0 | `impact.impact_type == "rear_end"` AND (`following_time_gap.gap_s < 2.0` OR `could_avoid.could_avoid == true`) |
| unsafe_lane_change | § 545.060 | yes | 0.75 | 1.0 | `lane_change.gap_s < 1.5` |
| unsafe_speed | § 545.351 | no | `min(0.40, 0.10 + 0.05*(over_mph-5))` | 0.5 | `speed_over_limit.over_mph > 5` |
| failed_to_avoid | General duty of care | no | 0.20 | 0.5 | `could_avoid.could_avoid == true` AND d is NOT a primary violator (no primary rule fired for d) |

Statute URLs: `https://statutes.capitol.texas.gov/Docs/TN/htm/TN.544.htm#544.007`,
`.../TN.545.htm#545.153` (and `#545.152`, `#545.062`, `#545.060`, `#545.351`).
§ 33.001: `https://statutes.capitol.texas.gov/Docs/CP/htm/CP.33.htm#33.001`.
`explain` is a format template filled with `{driver}`, `{other}` and the matched facts' value fields
(e.g. left_turn: `"{driver} turned left while {other} was {ttc_s:.1f} s away — close enough to be an immediate hazard."`).
The weight formula must be evaluated safely (no `eval` of YAML strings — implement `unsafe_speed`
scaling as a named formula in code, referenced from YAML by name).

## B2. Scoring — `backend/crashlens/fault/engine.py` (pure functions, no I/O)
- Rule confidence `c_r` = min confidence of the facts that satisfied its (non-optional-absent) conditions.
- Contribution = `w_r · c_r · k_r`. `S_d = Σ contributions charged to d`. `Fault_A = S_A/(S_A+S_B)`.
- If `S_A + S_B == 0` ⇒ `status: "insufficient_evidence"`, `split: null`, `split_range: null` (never a fake 50/50).
- **Uncertainty range**: band each fact's confidence to `[max(0, c-0.1), min(1, c+0.1)]`. Rerun twice:
  (i) rules charged to A use low-bound confidences, rules charged to B use high; (ii) the reverse.
  `split_range.A = [min, max]` of Fault_A over {nominal, i, ii}; `split_range.B` = complement.
- **Recovery (Civ. Prac. & Rem. Code § 33.001)** for `user_vehicle` u: `fault_pct = round(100·split[u])`;
  `barred = fault_pct > 50`; `recoverable_pct = 0 if barred else 100 - fault_pct`;
  `explanation` e.g. "At 9% responsibility, you could recover about 91% of your damages. At over 50%, you would recover nothing, which is why this number matters."
- **Acceptance (worked example from the spec):** on the unmodified demo facts the engine fires
  `left_turn_yield` on B (0.80 × 0.85 × 1.0 = 0.68) and `unsafe_speed` on A (0.15 × 0.9 × 0.5 = 0.0675);
  split **B 91% / A 9%** (Fault_B = 0.9097…). `failed_to_avoid` must NOT fire (F6 could_avoid is false).

## B3. Disputes — `backend/crashlens/disputes.py`
Evidence confidence table: `second_video 0.9, photo 0.7, witness 0.6, user_word 0.3`.
Effective facts are always recomputed by replaying all non-voided disputes, in order, over the ORIGINAL facts
(nothing is overwritten). For a dispute on fact f with original confidence c₀ and evidence confidence e:
- if `e > c₀` ⇒ **flipped**: `value = new_value` (merged over old value), `confidence = e`, `status = "corrected"`,
  `source = "dispute"`, `alternative = {"value": <previous value>, "confidence": <previous confidence>}`.
- else ⇒ **contested**: value unchanged, `confidence = c₀ · (1 − e_max)` where `e_max` is the strongest
  evidence among contested disputes on that fact so far; `status = "contested"`,
  `alternative = {"value": new_value, "confidence": e, "evidence_type": ...}`.
Demo acceptance: dispute F4 → `{"signal_state":"green_arrow"}` with `user_word` ⇒ contested, F4 conf 0.56,
split moves B 91% → ≈87%. Then another with `photo` ⇒ still contested (0.7 < 0.8), conf 0.24, B ≈74%.
Then `second_video` ⇒ flipped (0.9 > 0.8), left_turn_yield stops firing ⇒ A 100% (only A's speed rule left).

SQLite at `$CRASHLENS_DATA_DIR/crashlens.db` (default `backend/data/`, create dirs on demand; tests must use
a tmp dir). Table per spec §6.3 plus `evidence_confidence REAL, outcome TEXT, note TEXT, voided_at TEXT`;
`old_value`/`new_value` stored as JSON text; `old_split`/`new_split` = Fault_A before/after (NULL if insufficient);
`created_at` ISO-8601 UTC with `Z`. Also create the `outcomes` table from §6.3. Parameterized SQL only.

## B4. API (add to `api.py`)
| Method | Path | Does |
|---|---|---|
| GET | `/cases/{id}/verdict` | effective facts + fired rules + split + range + recovery + disputes |
| POST | `/cases/{id}/disputes` | body `{fact_id, new_value: object, evidence_type, note?, evidence_sha256?}` → `{dispute, verdict}`; 404 unknown case/fact; 422 bad evidence_type or new_value keys not in the fact's value |
| DELETE | `/cases/{id}/disputes` | voids (does not delete) all disputes for the case — demo reset; returns verdict |

Verdict model (add to `schemas.py` + `types.ts`):
`{case_id, evidence_sha256, status: "ok"|"insufficient_evidence", user_vehicle, split: {A,B}|null (fractions),
split_range: {A:[lo,hi], B:[lo,hi]}|null, scores: {A,B}, fired_rules: FiredRule[], facts: Fact[] (effective),
recovery: Recovery|null, disputes: DisputeRecord[], narrative: null, disclaimer: str}`.
`FiredRule = {rule_id, title, statute, statute_url, charges, primary, weight, confidence, causation, contribution, explanation, fact_ids}`.
`DisputeRecord = {id, fact_id, actor, old_value, new_value, evidence_type, evidence_confidence, outcome: "flipped"|"contested", old_split, new_split, note, created_at}`.
Disclaimer: "An evidence summary, not legal advice or an official fault determination."

## F1. Results screen (replaces the scaffold placeholder in `App.tsx`; split into components under `src/components/`)
Opened by `/?cached=1` or `/?case=<id>` (already handled by `caseIdFromUrl`). Dark, professional, legible.
Layout (desktop ≥1280px): header (case id, location, evidence SHA-256 + received time), main 3D replay pane,
timeline under it, right sidebar with fault split + rule cards; facts table + dispute log below. Must not
break at 1024px.

**3D replay (react-three-fiber)** — scene coords (x east, y north, metres) map to three.js `(x, 0, -y)`;
a heading θ (atan2 convention) maps to `rotation.y = θ` for a model whose forward axis is +x.
- `<Road>`: procedural `intersection_signal_4way` — asphalt cross of two roads sized from `lanes_per_dir`
  and `lane_width_m`, dashed yellow centre lines, white stop lines at `stop_line_offset_m`, grass/ground plane.
  Other templates may render a straight road fallback.
- `<Signal>`: pole + head whose lamp colour follows the state at current `t` (`states` are step functions).
- `<Car>`: low-poly box body + cabin sized from `size`, colour A blue `#3b82f6` / B red `#ef4444`; position and
  heading linearly interpolated between the two track samples around `t` (put the interpolation in a pure,
  unit-tested util `src/lib/track.ts`); drei `<Html>` label "A · 41 mph" above each car (speed × 2.237).
- Uncertainty: translucent rectangle around each car enlarged by `2·sigma` at that moment.
- `<Trails>`: drei `<Line>` of each path up to `t`.
- `<ImpactMarker>` at `impact.pos`, visible when `t ≥ impact.t`.
- Camera modes: **Top-down (default)**, Driver A (at A, 1.2 m up, looking along heading), Driver B, Orbit (OrbitControls only in this mode).

**Timeline**: one `t` in a zustand store (`src/store.ts`). Play/pause, scrubber 0…duration, 0.25× / 0.5× / 1× speed,
impact tick on the scrubber, readout `t = 4.80 s`. While playing, a `requestAnimationFrame` loop advances `t`; stop at end.

**Fault split**: horizontal bar A blue / B red with percentages, the uncertainty range shown, a marked 50% line,
the § 33.001 recovery sentence for the user's vehicle, and an explicit "Insufficient evidence" state. When the split
changes, animate old → new (~800 ms tween).

**Rule cards** (one per fired rule, coloured by charged driver): title, statute linked to `statute_url`
(new tab, `rel="noopener noreferrer"`), explanation sentence, contribution "+0.68 to B", the facts behind it each with
a confidence bar, a **Jump to moment** button (sets `t = fact.t` and pauses), and a **Dispute** button per fact.
Cards whose contribution changed after a dispute are highlighted briefly.

**Dispute dialog** (accessible modal: focus trap or at least focus on open, Esc closes, labelled): shows the fact and
its current value; a generic editor over the fact's `value` keys — enum select for `signal_state`
(red/yellow/green/green_arrow/unknown), number input for numbers, checkbox for booleans; evidence type select showing
each confidence; optional note. Submit → POST → verdict updates → split animates. Show API errors inline.
Contested facts get a "contested" badge and show the alternative version; corrected facts a "corrected" badge.

**Facts table** (all effective facts: id, driver, type, value, confidence, status, jump) and **Dispute log**
(each dispute: fact, change, evidence, outcome, split before → after) with a "Reset demo" button (DELETE).
Footer: the disclaimer.

## Tests required
- Backend (pytest): rules.yaml loads and every rule has statute + URL; worked example 91/9 (±0.5 pt);
  failed_to_avoid gating; insufficient evidence; range brackets nominal; recovery barred at 51% / not at 50%;
  each dispute path (contested ×2, flipped) with the demo numbers above; DB logging + void/reset; API endpoints
  incl. 404/422; no test writes into `backend/data/`.
- Frontend (vitest): `track.ts` interpolation (between samples, clamp before/after, heading wrap-around);
  split bar renders percentages + insufficient state; dispute dialog submits the right payload; store play/seek.
