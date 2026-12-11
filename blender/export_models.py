"""Export the procedural CrashLens vehicles as glTF binaries for the web replay.

    Blender -b --python blender/export_models.py -- frontend/public/models

Writes car.glb, suv.glb, pickup.glb (front along +X, origin on the ground under the centre). The body paint
material is named "Paint" so the viewer can tint it per driver (A blue, B red).
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cl_scene as cl  # noqa: E402


def export(vtype: str, out: Path) -> None:
    cl.reset()
    root = cl.make_vehicle(vtype, "#9ca3af", "vehicle")
    paint = bpy.data.materials.get("Paint_vehicle")
    if paint:
        paint.name = "Paint"
    # Bake modifiers (bevel) into the mesh so the web gets the rounded body.
    bpy.ops.object.select_all(action="DESELECT")
    for ob in [root, *cl.vehicle_parts(root)]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = root
    kwargs = dict(filepath=str(out), export_format="GLB", use_selection=True, export_apply=True, export_yup=True)
    try:
        bpy.ops.export_scene.gltf(**kwargs, export_animations=False)
    except TypeError:
        bpy.ops.export_scene.gltf(**kwargs)
    print(f"EXPORTED {out}")


def main(argv: list[str]) -> None:
    out_dir = Path(argv[0] if argv else "frontend/public/models").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for vtype in ("car", "suv", "pickup"):
        export(vtype, out_dir / f"{vtype}.glb")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
