# 3D model licences

| Files | Source | Licence |
|---|---|---|
| `kenney/sedan.glb`, `kenney/suv.glb`, `kenney/truck.glb`, `kenney/van.glb`, `kenney/delivery.glb`, `kenney/Textures/colormap.png` | Kenney, *Car Kit* 3.1 (2026-04-02), https://kenney.nl/assets/car-kit (archive SHA-256 `fac7dacac5c7874348cf19729af3ef205f3d366493edaf0a827d93f4fdf3d0c4`, downloaded 2026-12-10) | CC0 1.0 (`kenney/License.txt`, copied unchanged from the kit). Credit: Kenney (www.kenney.nl). |
| `car.glb`, `suv.glb`, `pickup.glb` | This project: `blender/export_models.py` | the project's own work |
| `crashlens/*.glb` (sedan, suv, pickup, van, box_truck, semi_tractor, semi_trailer, bus, motorcycle, bicycle_rider, pedestrian, cone, signal_head, stop_sign, yield_sign; 956 KB in all) | This project: `blender/build_replay_models.py`, built from Blender primitives in one style, unbranded | the project's own work (under the repository's licence, once chosen) |
| `../hdri/kloofendal_48d_partly_cloudy_puresky_1k.hdr` | Poly Haven, *Kloofendal 48d Partly Cloudy (Pure Sky)*, 1k HDR, https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | CC0 1.0. Authors: Greg Zaal (original), Jarod Guest (sky edits). |

The 3D replay now draws every type from `crashlens/` (`frontend/src/config/vehicleModels.ts`). The Kenney files and the
older `car.glb`/`suv.glb`/`pickup.glb` are no longer used by the replay; they are kept until the owner decides. The
procedural shapes in `frontend/src/lib/vehicleModel.ts` remain the fallback while a model loads or if one fails.
