# Limitations

Moved here from the README on 2026-12-23 (redesign Phase 3), unchanged.

## Limitations

Every known edge case with its severity, current tested behaviour and status: [docs/edge-cases.md](docs/edge-cases.md).

- **Self-calibration is the main error source.** With the true camera calibration the own speed is ~13 % off on KITTI
  and Argoverse 2; with corners placed automatically, about 30 % (29.2 % KITTI, 29.9 % Argoverse 2); with the user's
  clicks on painted lines (AV2 ideal clicks ±3 px) ~17 %. Margins follow the calibration source, so poor calibrations
  mostly abstain. Automatic corners are sensitive to small colour changes: when the video decoder changed, KITTI went
  from 20.4 % to 29.2 % and Argoverse 2 from 36.4 % to 29.9 % ([docs/results.md](results.md)).
- **Known wrong-driver rate under measured noise** (`results/fault_noise_45e2753.json`, 16 synthetic scenarios ×
  200 trials; see [Known limitation](#known-limitation)): 0.19 % with clicked calibration, 0.94 % with automatic
  corners (smooth noise, 1×). Where: (a) rear-ends
  (`rear-end`, `-weave`, `-drift`, `-longer-gap`): world-coordinate noise makes the car ahead appear to leave and
  re-enter the camera car's lane just before the impact, and the unsafe-lane-change rule charges it; the lane-paint
  position that would reject this is built but off (paint found on 3.7 % of Argoverse 2 frames, too few to measure
  its error). (b) `left-turn-camera-car` with automatic corners: the camera car's own turn isn't recovered (its
  heading stays straight), so a red light it sees after turning is credited to the oncoming car. How the app words
  these: a lane change from world coordinates is shown with lower confidence (x0.7) and the method "lateral move > 60% of a
  lane by 2 sigma in world coordinates (no lane paint: lower confidence)"; the oncoming car's light is shown as "inferred from A's light: same
  phase on the same axis, opposite across" with confidence 0.55 (a light read directly gets 0.55–0.95). A light
  inferred this way is never firm on its own: when it is the only violation charged to a driver, the verdict is
  labelled low confidence, its range reaches 50 %, and the app says "CrashLens reads only driver A's light and works out driver
  B's from it, which can be wrong (for example during an all-red interval or a protected left-arrow phase)."
  (Reworded 2026-12-23; the earlier wording said B's light "wasn't seen", but its red heads are in view, facing B.) Measured (`fault_noise_45e2753`, all levels): every `left-turn-camera-car` wrong-driver trial is labelled low
  confidence with that reason (27/27 auto smooth 1×, 38/38 harsh, 43/43 smooth 2×, 1/1 oracle). None of the rear-end
  wrong-driver trials is (0 of 6 clicked, 0 of 3 auto, smooth 1×): those read as a normal-confidence verdict with the
  lane change listed at lower fact confidence. That is the residual risk: 0.19 % (clicked, 6/3,200) and 0.09 % (auto,
  3/3,200) of trials give a wrong driver without a low-confidence label.
- **Texas statutes only; two vehicles only** (a third vehicle in or near contact is refused); **one forward-facing
  camera in an involved vehicle** (rear-facing cameras and bystander footage are refused).

- One forward camera; the other car must be visible and on the same flat road plane.
- Daylight, dry, rendered clips only for measured accuracy; night, rain glare and heavy occlusion are untested.
- Needs visible lane markings for calibration; roads without dashes fall back to an assumed lens angle.
- Light colour is reported only when the lamp is large enough to read; otherwise "not seen".
- Tracking can be sensitive to small changes in the scene. On 2026-12-23 the red-light sample was re-rendered with only
  the traffic lights' appearance changed (lenses recessed into deeper, darker visors so the cross street's red lamps
  couldn't be read from the camera car). The tracker then lost car B just before the impact (its track broke over
  frames 50 to 64, and far fewer heads were detected as traffic lights: 24 against 122), so the reconstruction failed
  and the result was no verdict. The same scene re-rendered without that change still gives the correct verdict. The
  shipped clip keeps its original lights; details in `docs/redesign/STATUS.md`.
- Edited or broadcast videos with several views must be cropped to the road camera (suggested automatically from
  panel edges and blurred side-fill); a top/bottom split-screen with no blur and no vertical border is not detected.
- When more than one vehicle could be the other party, the user must tap it; it is auto-selected only when exactly
  one is plausibly approaching.
- The left-of-centre rule needs the user to say the lane's left line is the centre line; passing and obstructions
  can't be seen in a two-vehicle reconstruction and only lower its confidence.
- The line-scan speed cue ignores motion slower than ~7 mph (it can't tell it from image-fixed structure); slower
  speeds come from feature tracking.
- Burned-in speed / limit overlays are read with Apple Vision (macOS only); elsewhere they are ignored.
- The camera-height prior depends on the camera vehicle's type, which the user states at upload; a wrong type can
  reject the true camera height (the bridge clip uploaded as a car: 4.04 m rejected; as a semi: 3.55 m accepted).
- Vehicle sizes are typical values per type, not the actual vehicles'. A box's bottom edge is taken as the vehicle's
  nearest end at road level (contact-to-centre = half the length); the real contact is often a tyre, closer to the
  centre. On the synthetic clips, giving B its true (longer) size raised B's median position error by 0.15 m in
  every distance bin (1.13 -> 1.28 m at 0-10 m), so this offset is part of that error (docs/edge-cases.md V-02).
- B's suggested type comes from its detector class and a height measured from its boxes; the height can misread
  (on the bridge clip a car measured 2.9-3.3 m and was suggested as a van). It is a suggestion the user confirms.
- A semi with trailer is one rectangle; the trailer's swing in a turn isn't modelled (its facts lose confidence).
- Outside evidence is never interpreted automatically: photos are tagged by the user, and pre-fill only suggests.
  The pre-fill parser looks for CR-3 field labels and misses fields on layouts it doesn't recognise; scanned PDFs
  without a text layer aren't OCR'd (upload a photo of the page instead). HEIC and OCR need macOS.
- Police contributing-factor codes and cited statutes map to a rule only where the code names the same duty
  (`evidence/cr3.py`); other codes are shown but change nothing. Snow, slush and ice use the wet friction (an
  over-estimate): the stopping-distance model has only dry and wet.
- Refused for now, with a reason: rear-facing cameras, footage from a camera car that wasn't in the crash, crashes
  with a third vehicle in or near contact, and a suspected track swap near the impact that the user hasn't confirmed.
- One case is analysed at a time; others wait with a "queued" status.
- Facts use only what was measured: samples are typed measured / interpolated (gap <= 0.3 s) / assumed, and a fact
  whose window needs an assumed sample is not produced. Before a vehicle is first seen, or when the camera car's own
  motion can't be measured, the replay shows a labelled ghost on a lane-following prior; on clips where own motion
  is measured on few frames (the bridge clip: 15 of 69), fewer facts are available and verdicts are more often low
  confidence or abstentions.
- A verdict resting on one weak primary rule (evidence < 0.30) or on a fact that stops holding within 2 sigma is
  labelled low confidence with a widened range; the 0.30 threshold comes from 3 synthetic clips only.

## Future work

**Second-video analysis.** A second video is stored, hashed and listed, but not analysed: reconstructing from two
unsynchronised cameras needs time alignment and a shared ground plane.

**AI photo interpretation.** Photos are tagged by the user; nothing reads damage, signs or road conditions from the
pixels.

**Articulated tractor-trailer.** A semi with trailer is one long rectangle; modelling the tractor and trailer as two
linked bodies would follow the trailer's swing in a turn instead of only lowering confidence.

**Rear-facing cameras and witness footage (refused today).** A rear camera reverses the geometry (the scene recedes
from the camera, the camera car is the one being approached); witness footage needs both drivers to be other
vehicles, with the camera car's own motion only as the viewpoint. Both are refused at upload until that is built.

**Multi-vehicle crashes (refused today).** Facts and rules are written for two drivers; a third vehicle in contact
needs per-pair facts and a split across three or more parties.

## A tiny colour difference can move a reconstruction by metres

The same left-turn clip, decoded by the same OpenCV version on a Mac and on Linux, gives pixels that differ by a
level or two (their bundled FFmpeg builds convert YUV to colour differently; the decoded YUV itself is identical).
That was enough to move car B by up to 3.2 m in the left-turn sample's reconstruction, and 5.6 m in lane-change, with
the same verdicts. Small, invisible changes to the picture can shift where a far car is placed, so positions of a
distant car should be read with their stated error, not as exact. Decoding is now identical on every computer
(crashlens/pipeline/decode.py: PyAV and one fixed colour converter), so every machine starts from the same pixels.

## Rounding differences alone can move a lane-change car by about 2.5 m

Even with identical pixels and identical detections, two Linux machines with different CPU models placed the cars in
the lane-change sample about 2.5 m apart (3.1 m in the first comparison; red light and left turn about 2 cm, rear-end
8 cm), with the same verdicts. OpenCV, numpy's OpenBLAS and PyTorch each choose code paths for the CPU they run on
(AVX2, AVX-512, FMA), and those round differently; the lane-change reconstruction amplifies that into metres.
crashlens/cpu.py pins those code paths to one baseline on every x86 machine, so x86 machines with different CPU
models give the same result (checked on CI's runners, listed in docs/redesign/STATUS.md). That makes the result repeatable, not more accurate: the 2.5 m shows how sensitive that reconstruction
is, and the pinned answer is one of those nearby answers, not a better one. The Mac (ARM) is not pinned and uses its
own code paths, so a Mac and Linux can still differ slightly: on the four samples by 3 to 16 cm, with the same verdicts.

## A left turn hit early in the turn gets no verdict, even with perfect tracks

The interrupted-turn test needs the turning car to have moved more than half a lane to its left, by two sigma. In
the core left-turn clip (samples/left-turn) the car is hit so early in its turn that, with perfect tracks from the
truth, it falls 0.43 m short: no left-turn fact, so no verdict. The old site demo passed only through measurement
error (car B measured 1.27 m too far left at its first sighting, which added 0.59 m of leftward travel and made it
pass by 0.14 m). The site's left-turn demo is now a clip hit later in the turn (samples/demo/left-turn, chosen from
the truth so every check clears by at least 0.5 m); the core clip stays in make eval and the fault trials unchanged.
