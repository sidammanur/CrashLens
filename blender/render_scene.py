"""Render a reconstructed CrashLens scene.json as a realistic replay video (Blender EEVEE).

    Blender -b --python blender/render_scene.py -- <scene.json> <out.mp4>
        [--width 1280 --height 720 --view chase|aerial]

Same procedural road, signals and vehicles as the dashcam renderer, driven by the reconstructed tracks. The
camera follows the two vehicles from an elevated three-quarter view and settles on the impact point, so the
right-of-way facts (lanes, stop lines, the signal faces and their colours) are all in shot.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cl_scene as cl  # noqa: E402


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--view", choices=("chase", "aerial"), default="chase")
    ap.add_argument("--still", type=float, default=None, help="render one PNG at this scene time instead")
    a = ap.parse_args(argv)

    scene = json.loads(Path(a.scene).read_text())
    frames = max(2, round(scene["duration_s"] * a.fps) + 1)
    cl.reset()
    cl.world_and_sun()
    cl.build_road(scene["road"])
    cl.place_signals(scene, a.fps, frames)
    cl.place_stop_signs(scene)
    roots = {}
    for v in scene["vehicles"]:
        root = cl.make_vehicle(v["type"], v["color"], f"veh_{v['id']}", v["size"])
        cl.animate_vehicle(root, v["track"], a.fps, frames)
        roots[v["id"]] = root

    # Camera rig: an empty that follows the midpoint of the two cars, easing onto the impact point.
    imp = scene["impact"]
    ix, iy = imp["pos"]
    t_imp = float(imp["t"])
    a_tr = next(v["track"] for v in scene["vehicles"] if v["id"] == "A")
    b_tr = next(v["track"] for v in scene["vehicles"] if v["id"] == "B")
    target = bpy.data.objects.new("cam_target", None)
    bpy.context.scene.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("replay")
    cam_data.lens = 28 if a.view == "chase" else 35
    cam_data.clip_end = 800
    cam = bpy.data.objects.new("replay", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    trk = cam.constraints.new("TRACK_TO")
    trk.target = target
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    a0 = a_tr[0]
    back = (-math.cos(a0["heading"]), -math.sin(a0["heading"]))  # behind A's initial direction
    side = (math.sin(a0["heading"]), -math.cos(a0["heading"]))  # to A's right
    for f in range(1, frames + 1):
        t = (f - 1) / a.fps
        pa, pb = cl.pose_at(a_tr, t), cl.pose_at(b_tr, t)
        mx, my = (pa["x"] + pb["x"]) / 2, (pa["y"] + pb["y"]) / 2
        w = min(1.0, max(0.0, (t - (t_imp - 2.5)) / 2.0))  # ease onto the impact point over the last 2.5 s
        w = w * w * (3 - 2 * w)
        tx, ty = mx + (ix - mx) * w, my + (iy - my) * w
        spread = math.hypot(pa["x"] - pb["x"], pa["y"] - pb["y"])
        if a.view == "aerial":
            dist, height = 8 + 0.3 * spread, 34 + 0.6 * spread
        else:
            dist, height = 20 + 0.4 * spread, 11 + 0.25 * spread
        dist, height = min(dist, 45), min(height, 70)
        target.location = (tx, ty, 0.8)
        # Stay inside the road corridor (buildings line it): straight back along A's road, nudged over the
        # centre line (left of A), high enough to see over both cars.
        lateral = -min(3.5, 0.12 * dist)
        cam.location = (tx + back[0] * dist + side[0] * lateral, ty + back[1] * dist + side[1] * lateral, height)
        target.keyframe_insert("location", frame=f)
        cam.keyframe_insert("location", frame=f)
    cl.linear(target)

    out = str(Path(a.out).resolve())
    cl.render_settings(a.width, a.height, a.fps, frames, out, samples=a.samples)
    sc = bpy.context.scene
    if a.still is not None:
        sc.frame_set(round(a.still * a.fps) + 1)
        sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
    else:
        bpy.ops.render.render(animation=True)
    print(f"RENDERED {out}")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
