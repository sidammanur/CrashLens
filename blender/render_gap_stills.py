"""Render the landing hero's "what if" dashcam stills: one frame of a scenario per gap step, with vehicle A moved along
its lane and everything else (B, lights, signs) as in the clip at that frame. Also writes, for each still, where B is
in the picture (its mesh projected through the same camera), as fractions of the frame.

    Blender -b --python blender/render_gap_stills.py -- plan.json

plan.json (written by backend/scripts/hero_gap_stills.py):
    {"truth": "...truth.json", "frame": 119, "width": 1280, "height": 720, "hfov": 110, "fps": 30, "samples": 16,
     "out_dir": "...", "steps": [{"name": "g050", "shift_m": [dx, dy]}, ...]}
`frame` is a Blender frame (1-based: frame f shows the clip at (f - 1) / fps). Each step's PNG is <out_dir>/<name>.png;
B's boxes go to <out_dir>/boxes.json as {name: [x0, y0, x1, y1]}.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cl_scene as cl  # noqa: E402
from render_dashcam import build  # noqa: E402


def b_box(sc, cam, root) -> list[float] | None:
    """B's tight box in the picture: every vertex of its body, projected (x right, y down, 0..1)."""
    dg = bpy.context.evaluated_depsgraph_get()
    xs, ys = [], []
    for part in cl.vehicle_parts(root):
        if part.type != "MESH":
            continue
        ev = part.evaluated_get(dg)
        mesh = ev.to_mesh()
        for v in mesh.vertices:
            p = world_to_camera_view(sc, cam, ev.matrix_world @ v.co)
            if p.z > 0:
                xs.append(p.x)
                ys.append(1.0 - p.y)
        ev.to_mesh_clear()
    if not xs:
        return None
    clamp = lambda u: min(1.0, max(0.0, u))  # noqa: E731
    box = [clamp(min(xs)), clamp(min(ys)), clamp(max(xs)), clamp(max(ys))]
    return box if box[2] > box[0] and box[3] > box[1] else None


def main(plan_path: str) -> None:
    plan = json.loads(Path(plan_path).read_text())
    scene = json.loads(Path(plan["truth"]).read_text())
    built = build(scene, plan["fps"], plan["hfov"])
    roots, cam = built["roots"], built["camera"]
    # A (and the dashcam on it) under one empty: moving the empty moves A along its lane without touching its keys
    shift = bpy.data.objects.new("a_shift", None)
    bpy.context.scene.collection.objects.link(shift)
    roots["A"].parent = shift
    out_dir = Path(plan["out_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = round(scene["duration_s"] * plan["fps"])
    cl.render_settings(plan["width"], plan["height"], plan["fps"], frames, str(out_dir / "x"), samples=plan["samples"])
    sc = bpy.context.scene
    sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"
    boxes = {}
    for step in plan["steps"]:
        shift.location = (step["shift_m"][0], step["shift_m"][1], 0.0)
        sc.frame_set(plan["frame"])
        sc.render.filepath = str(out_dir / f"{step['name']}.png")
        bpy.ops.render.render(write_still=True)
        boxes[step["name"]] = b_box(sc, cam, roots["B"])
        print(f"RENDERED {step['name']} shift {step['shift_m']} box {boxes[step['name']]}")
    (out_dir / "boxes.json").write_text(json.dumps(boxes, indent=1))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1])
