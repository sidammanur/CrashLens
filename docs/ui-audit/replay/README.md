# Replay: "plain box" regression (2026-12-13)

Before/after of the 3D replay, top-down and orbit views, replay time 4.5 s (impact at 5.0 s), canvas only.
Cases: the bundled demo case (`demo-left-turn`, the synthetic left-turn sample) and one copy of it per vehicle type
(B set to that type with its `vehicle_types.yaml` dimensions; scratch data, not saved anywhere). The owner's bridge
case (semi with trailer) was captured too but is kept out of git (a real case).

## Root cause (no model file failed to load)

Network capture on the owner's cases: no `.glb` request failed; `van.glb` and its texture load with 200 when the van is
on screen, and no 404 is a model (the 404s are `favicon.ico` and the optional `/type-change`). The box had two sources,
both in `frontend/src/components/Car.tsx`, both by design rather than a load failure:

1. **Assumed position drawn as a box** (since `0ec5c1d`, 2026-11-29): whenever a vehicle's position at the current
   time is assumed (not visible in the video), the car was replaced by a translucent footprint box. On the bridge
   cases the camera car's own motion was measured on only 17-22 % of the clip, so the camera car was that box for most
   of the replay, whatever its type.
2. **Semi tractor, semi with trailer, bus, motorcycle have no model file** (since `ae3171c`, 2026-12-10): they were
   drawn from axis-aligned boxes (`lib/vehicleModel.ts` `proceduralParts`).

## Fix

- A ghosted (assumed-position) vehicle keeps its own shape, its model or silhouette, drawn translucent; the "not
  visible" label and dashed path are unchanged. Decision in one place: `lib/vehicleLook.ts`.
- Types without a model file are a smooth silhouette (rounded body and cabin, round wheels) sized to the type, and the
  console names the missing model once per type.
- Tests: every mapped `.glb` exists, parses as glTF 2.0 and has geometry (`lib/glb.test.ts`); every vehicle in the
  shipped sample cases renders as its model at every sample time (`lib/vehicleLook.test.ts`); silhouettes have round
  wheels (`lib/vehicleModel.test.ts`).
