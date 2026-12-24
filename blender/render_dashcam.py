"""Render a synthetic dashcam clip of a ground-truth scenario, filmed from inside vehicle A.

    Blender -b --python blender/render_dashcam.py -- samples/left-turn/truth.json samples/left-turn/dashcam.mp4 \
        [--width 1280 --height 720 --hfov 110 --still 150]

The camera is fixed to A's windshield (a real dashcam doesn't move relative to its car), A's own body is
hidden from the camera, and a short jolt is keyed at the impact frame. `--still N` renders one PNG frame
instead of the clip (for a quick look).
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cl_scene as cl  # noqa: E402

MOUNT = (0.9, 0.0, 1.32)  # camera position in A's body frame: behind the windshield, near the mirror


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("truth")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--hfov", type=float, default=110.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--still", type=int, default=None)
    a = ap.parse_args(argv)

    scene = json.loads(Path(a.truth).read_text())
    frames = round(scene["duration_s"] * a.fps)
    build(scene, a.fps, a.hfov)
    out = str(Path(a.out).resolve())
    cl.render_settings(a.width, a.height, a.fps, frames, out, samples=a.samples)
    sc = bpy.context.scene
    if a.still is not None:
        sc.frame_set(a.still)
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    print(f"RENDERED {out}")


def build(scene: dict, fps: int, hfov: float) -> dict:
    """The scenario's road, lights, signs and vehicles, animated, with the dashcam on A. Returns the vehicle roots
    by id and the camera (blender/render_gap_stills.py reuses this)."""
    frames = round(scene["duration_s"] * fps)
    cl.reset()
    cl.world_and_sun()
    cl.build_road(scene["road"])
    cl.place_signals(scene, fps, frames)
    cl.place_stop_signs(scene)

    roots = {}
    for v in scene["vehicles"]:
        root = cl.make_vehicle(v["type"], v["color"], f"veh_{v['id']}", v["size"])
        cl.animate_vehicle(root, v["track"], fps, frames)
        roots[v["id"]] = root
    for part in cl.vehicle_parts(roots["A"]):
        part.visible_camera = False  # we are inside A: its body would fill the frame

    mount = bpy.data.objects.new("dashcam_mount", None)
    bpy.context.scene.collection.objects.link(mount)
    mount.parent = roots["A"]
    mount.location = MOUNT
    cam_data = bpy.data.cameras.new("dashcam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.angle = math.radians(hfov)
    cam_data.clip_start = 0.1
    cam_data.clip_end = 600
    cam = bpy.data.objects.new("dashcam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.parent = mount
    cam.rotation_euler = (math.radians(88.5), 0.0, math.radians(-90.0))  # look along +X, pitched 1.5 deg down
    bpy.context.scene.camera = cam

    # Impact jolt: a few frames of violent shake on the mount, then settle.
    f_imp = round(scene["impact"]["t"] * fps) + 1
    rnd = random.Random(3)
    for f in range(f_imp - 1, f_imp + 9):
        k = f - f_imp
        amp = 0.0 if k < 0 or k > 7 else math.exp(-0.35 * k)
        # a real collision whips a windshield camera hard: several degrees of pitch/yaw and ~10 cm of travel
        mount.location = (
            MOUNT[0] + amp * rnd.uniform(-0.12, 0.12),
            amp * rnd.uniform(-0.12, 0.12),
            MOUNT[2] + amp * rnd.uniform(-0.1, 0.1),
        )
        mount.rotation_euler = (
            amp * math.radians(rnd.uniform(-9, 9)),
            amp * math.radians(rnd.uniform(-7, 7)),
            amp * math.radians(rnd.uniform(-9, 9)),
        )
        mount.keyframe_insert("location", frame=f)
        mount.keyframe_insert("rotation_euler", frame=f)
    return {"roots": roots, "camera": cam}


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
