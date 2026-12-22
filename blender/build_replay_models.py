"""Build the 3D replay's model set (one consistent, unbranded style) and export one .glb per model.

    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python blender/build_replay_models.py -- \
        frontend/public/models/crashlens

Every model is built here from primitives (the project's own work, dedicated CC0; see frontend/public/models/
LICENSES.md). Conventions the replay relies on (frontend/src/components/Car.tsx):
  * front along glTF +Z (Blender -Y), up +Y (Blender +Z), origin on the ground under the footprint centre;
  * real proportions at the type's typical size (vehicle_types.yaml); the replay rescales to the case's size;
  * materials by name: paint (tinted to the sampled colour), glass, trim, tyre, rim, lamp_front, lamp_brake (lit when
    braking), and for signals lens_red / lens_yellow / lens_green / lens_arrow (lit by state);
  * wheels are separate nodes named wheel_*, origin on the axle, spinning about their local X axis.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy

# ------------------------------------------------------------------ scene and materials
MATS = {  # name: (base colour, metallic, roughness, emission strength)
    "paint": ((0.80, 0.81, 0.83, 1), 0.25, 0.32, 0.0),
    "glass": ((0.06, 0.08, 0.11, 1), 0.0, 0.08, 0.0),
    "trim": ((0.10, 0.11, 0.12, 1), 0.0, 0.6, 0.0),
    "tyre": ((0.035, 0.035, 0.038, 1), 0.0, 0.9, 0.0),
    "rim": ((0.62, 0.64, 0.67, 1), 0.8, 0.35, 0.0),
    "lamp_front": ((0.95, 0.94, 0.88, 1), 0.0, 0.2, 0.6),
    "lamp_brake": ((0.45, 0.04, 0.04, 1), 0.0, 0.3, 0.0),
    "cargo": ((0.86, 0.87, 0.88, 1), 0.0, 0.55, 0.0),
    "skin": ((0.55, 0.42, 0.34, 1), 0.0, 0.7, 0.0),
    "cloth": ((0.22, 0.25, 0.30, 1), 0.0, 0.85, 0.0),
    "cone": ((0.95, 0.38, 0.05, 1), 0.0, 0.55, 0.0),
    "reflective": ((0.92, 0.92, 0.92, 1), 0.0, 0.3, 0.0),
    "pole": ((0.42, 0.44, 0.46, 1), 0.6, 0.45, 0.0),
    "housing": ((0.09, 0.10, 0.10, 1), 0.0, 0.6, 0.0),
    "lens_red": ((0.25, 0.03, 0.03, 1), 0.0, 0.15, 0.0),
    "lens_yellow": ((0.28, 0.20, 0.02, 1), 0.0, 0.15, 0.0),
    "lens_green": ((0.02, 0.22, 0.10, 1), 0.0, 0.15, 0.0),
    "lens_arrow": ((0.02, 0.22, 0.10, 1), 0.0, 0.15, 0.0),
    "sign_red": ((0.70, 0.05, 0.06, 1), 0.0, 0.45, 0.0),
    "sign_white": ((0.93, 0.93, 0.92, 1), 0.0, 0.45, 0.0),
}


def reset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, (col, met, rough, emit) in MATS.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = emit


def mat(obj, name: str) -> None:
    obj.data.materials.clear()
    obj.data.materials.append(bpy.data.materials[name])


def finish(obj, bevel: float = 0.0, segments: int = 3, smooth_angle: float = 40.0) -> None:
    if bevel > 0:
        m = obj.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = segments
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(30)
        m.harden_normals = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    obj.select_set(False)


def profile_solid(name: str, pts: list[tuple[float, float]], x0: float, x1: float, material: str, bevel: float = 0.06):
    """Extrude a side profile across the vehicle. pts: (u, z) with u forward (rear -, front +), z up; the solid
    spans x0..x1 across. Blender: forward = -Y."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    left = [bm.verts.new((x0, -u, z)) for u, z in pts]
    right = [bm.verts.new((x1, -u, z)) for u, z in pts]
    bm.faces.new(list(reversed(left)))
    bm.faces.new(right)
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        bm.faces.new((left[i], left[j], right[j], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    mat(obj, material)
    finish(obj, bevel)
    return obj


def box(
    name: str, u0: float, u1: float, x0: float, x1: float, z0: float, z1: float, material: str, bevel: float = 0.04
):
    return profile_solid(name, [(u0, z0), (u1, z0), (u1, z1), (u0, z1)], x0, x1, material, bevel)


def cylinder(name: str, r: float, depth: float, loc, rot, material: str, verts: int = 24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    mat(obj, material)
    finish(obj, 0.0)
    return obj


def wheel(name: str, u: float, x: float, r: float, width: float):
    """A tyre with a rim, as one node whose origin is the axle; spins about its local X."""
    tyre = cylinder(name, r, width, (x, -u, r), (0, math.pi / 2, 0), "tyre", 28)
    m = tyre.modifiers.new("bevel", "BEVEL")
    m.width, m.segments = r * 0.18, 3
    rim = cylinder(name + "_rim", r * 0.62, width * 1.04, (x, -u, r), (0, math.pi / 2, 0), "rim", 20)
    rim.parent = tyre
    rim.matrix_parent_inverse = tyre.matrix_world.inverted()
    return tyre


def wheels(axles: list[float], track: float, r: float, width: float = 0.24) -> None:
    for k, u in enumerate(axles):
        for side, x in (("L", -track / 2), ("R", track / 2)):
            wheel(f"wheel_{k}{side}", u, x, r, width)


def lamps(front_u: float, rear_u: float, z_front: float, z_rear: float, half_w: float, depth: float = 0.05) -> None:
    for side in (-1, 1):
        x = side * (half_w - 0.25)
        box(f"lamp_front_{side}", front_u - depth, front_u + 0.01, x - 0.18, x + 0.18, z_front, z_front + 0.12,
            "lamp_front", 0.01)  # fmt: skip
        box(f"lamp_brake_{side}", rear_u - 0.01, rear_u + depth, x - 0.2, x + 0.2, z_rear, z_rear + 0.12,
            "lamp_brake", 0.01)  # fmt: skip


# ------------------------------------------------------------------ vehicles (front = +u)
def car_like(L, W, H, hood_h, belt_h, cabin_front, cabin_rear, roof_front, roof_rear, r=0.34, clearance=0.18) -> None:
    f, b = L / 2, -L / 2
    body = [(b + 0.15, clearance), (b, clearance + 0.12), (b + 0.08, belt_h - 0.06), (b + 0.35, belt_h),
            (f - 0.9, hood_h), (f - 0.08, hood_h - 0.12), (f, clearance + 0.25), (f - 0.15, clearance)]  # fmt: skip
    profile_solid("body", body, -W / 2, W / 2, "paint", 0.08)
    cabin = [(cabin_rear, belt_h - 0.02), (cabin_front, hood_h - 0.02), (roof_front, H - 0.05), (roof_rear, H - 0.05)]
    profile_solid("greenhouse", cabin, -W / 2 + 0.1, W / 2 - 0.1, "glass", 0.05)
    profile_solid("roof", [(roof_rear + 0.06, H - 0.07), (roof_front - 0.06, H - 0.07), (roof_front - 0.12, H),
                           (roof_rear + 0.12, H)], -W / 2 + 0.14, W / 2 - 0.14, "paint", 0.03)  # fmt: skip
    wheels([f - 0.85 - r * 0.4, b + 0.8 + r * 0.4], W - 0.2, r)
    lamps(f, b, hood_h - 0.22, belt_h - 0.2, W / 2)


def sedan():
    car_like(4.5, 1.8, 1.45, 0.86, 0.95, 0.75, -1.25, 0.05, -0.85)


def suv():
    car_like(4.8, 1.9, 1.75, 1.05, 1.12, 1.0, -2.1, 0.45, -1.95, r=0.38, clearance=0.25)


def van():
    car_like(5.1, 2.0, 1.95, 1.05, 1.1, 1.65, -2.4, 1.2, -2.35, r=0.36, clearance=0.2)


def pickup():
    L, W, H, r = 5.8, 2.0, 1.85, 0.4
    f, b = L / 2, -L / 2
    profile_solid("body", [(f - 0.2, 0.3), (f, 0.45), (f - 0.1, 1.05), (f - 1.2, 1.12), (f - 2.6, 1.12),
                           (f - 2.6, 0.3)], -W / 2, W / 2, "paint", 0.08)  # fmt: skip
    profile_solid("greenhouse", [(f - 2.55, 1.1), (f - 1.25, 1.1), (f - 1.9, H - 0.04), (f - 2.5, H - 0.04)],
                  -W / 2 + 0.1, W / 2 - 0.1, "glass", 0.05)  # fmt: skip
    box("roof", f - 2.5, f - 1.9, -W / 2 + 0.12, W / 2 - 0.12, H - 0.06, H, "paint", 0.03)
    box("bed_floor", b + 0.05, f - 2.65, -W / 2, W / 2, 0.3, 0.62, "paint", 0.05)
    box("bed_side_L", b + 0.05, f - 2.65, -W / 2, -W / 2 + 0.08, 0.62, 1.1, "paint", 0.03)
    box("bed_side_R", b + 0.05, f - 2.65, W / 2 - 0.08, W / 2, 0.62, 1.1, "paint", 0.03)
    box("tailgate", b, b + 0.08, -W / 2, W / 2, 0.62, 1.1, "paint", 0.03)
    wheels([f - 1.0, b + 1.2], W - 0.15, r)
    lamps(f, b, 0.85, 0.85, W / 2)


def box_truck():
    L, W, H, r = 7.3, 2.4, 3.2, 0.48
    f, b = L / 2, -L / 2
    profile_solid("cab", [(f - 2.2, 0.45), (f, 0.45), (f, 1.5), (f - 0.35, 2.55), (f - 2.2, 2.55)],
                  -W / 2 + 0.05, W / 2 - 0.05, "paint", 0.09)  # fmt: skip
    profile_solid("windshield", [(f - 0.12, 1.55), (f - 0.02, 1.55), (f - 0.33, 2.45), (f - 0.45, 2.45)],
                  -W / 2 + 0.2, W / 2 - 0.2, "glass", 0.02)  # fmt: skip
    box("cargo_box", b, f - 2.3, -W / 2, W / 2, 0.75, H, "cargo", 0.05)
    box("chassis", b + 0.2, f - 0.2, -W / 2 + 0.35, W / 2 - 0.35, 0.4, 0.75, "trim", 0.02)
    wheels([f - 1.2, b + 1.6], W - 0.3, r, 0.3)
    lamps(f, b, 0.75, 0.6, W / 2)


def tractor_cab(f: float, W: float, H: float, cab_l: float = 2.4) -> None:
    profile_solid("cab", [(f - cab_l, 0.95), (f, 0.95), (f - 0.05, 1.7), (f - 0.4, H - 0.6), (f - cab_l, H)],
                  -W / 2 + 0.05, W / 2 - 0.05, "paint", 0.1)  # fmt: skip
    box("grille", f - 0.05, f + 0.01, -W / 2 + 0.3, W / 2 - 0.3, 0.6, 1.5, "trim", 0.02)
    profile_solid("windshield", [(f - 0.2, 1.75), (f - 0.08, 1.75), (f - 0.42, H - 0.7), (f - 0.55, H - 0.7)],
                  -W / 2 + 0.2, W / 2 - 0.2, "glass", 0.02)  # fmt: skip


def semi_tractor():
    L, W, H, r = 6.5, 2.5, 4.0, 0.52
    f, b = L / 2, -L / 2
    tractor_cab(f, W, H)
    box("chassis", b + 0.1, f - 0.3, -W / 2 + 0.4, W / 2 - 0.4, 0.55, 1.0, "trim", 0.03)
    box("fifth_wheel", b + 0.6, b + 1.8, -0.6, 0.6, 1.0, 1.15, "trim", 0.03)
    wheels([f - 1.1, b + 1.6, b + 0.4], W - 0.3, r, 0.34)
    lamps(f, b, 0.95, 0.9, W / 2)


def semi_trailer():
    L, W, H, r = 21.0, 2.6, 4.1, 0.52
    f, b = L / 2, -L / 2
    tractor_cab(f, W, H - 0.1)
    box("tractor_chassis", f - 6.3, f - 0.3, -W / 2 + 0.4, W / 2 - 0.4, 0.55, 1.0, "trim", 0.03)
    box("trailer", b, f - 2.7, -W / 2, W / 2, 1.2, H, "cargo", 0.05)
    box("trailer_skirt", b + 2.5, f - 7.5, -W / 2 + 0.05, W / 2 - 0.05, 0.6, 1.2, "trim", 0.02)
    wheels([f - 1.1, f - 4.9, f - 6.1, b + 2.6, b + 1.4], W - 0.3, r, 0.34)
    lamps(f, b, 0.95, 0.95, W / 2)


def bus():
    L, W, H, r = 12.2, 2.55, 3.2, 0.5
    f, b = L / 2, -L / 2
    profile_solid("body", [(b, 0.35), (f, 0.35), (f, 1.0), (f - 0.15, H - 0.1), (b + 0.1, H - 0.1), (b, H - 0.4)],
                  -W / 2, W / 2, "paint", 0.12)  # fmt: skip
    box("window_band", b + 0.5, f - 0.35, -W / 2 - 0.01, W / 2 + 0.01, 1.45, H - 0.55, "glass", 0.04)
    box("windshield", f - 0.18, f + 0.01, -W / 2 + 0.12, W / 2 - 0.12, 1.1, H - 0.3, "glass", 0.04)
    wheels([f - 2.6, b + 3.1], W - 0.3, r, 0.3)
    lamps(f, b, 0.6, 0.7, W / 2)


def rider(u: float, z_seat: float, lean: float = 0.25) -> None:
    box("rider_legs", u - 0.25, u + 0.2, -0.2, 0.2, z_seat - 0.45, z_seat + 0.05, "cloth", 0.06)
    profile_solid("rider_torso", [(u - 0.2, z_seat), (u + 0.1, z_seat), (u + 0.1 + lean, z_seat + 0.6),
                                  (u - 0.2 + lean, z_seat + 0.62)], -0.21, 0.21, "cloth", 0.07)  # fmt: skip
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(0, -(u + lean - 0.02), z_seat + 0.85),
                                         segments=20, ring_count=12)  # fmt: skip
    head = bpy.context.active_object
    head.name = "rider_helmet"
    mat(head, "trim")
    finish(head)


def motorcycle():
    L, r = 2.2, 0.32
    f, b = L / 2, -L / 2
    profile_solid("body", [(b + 0.35, 0.45), (f - 0.45, 0.45), (f - 0.3, 0.75), (f - 0.6, 0.95), (b + 0.6, 0.85),
                           (b + 0.2, 0.7)], -0.16, 0.16, "paint", 0.06)  # fmt: skip
    box("fork", f - 0.42, f - 0.32, -0.12, 0.12, r, 1.05, "rim", 0.02)
    box("handlebar", f - 0.5, f - 0.4, -0.38, 0.38, 1.0, 1.06, "trim", 0.02)
    wheel("wheel_0F", f - r - 0.02, 0.0, r, 0.12)
    wheel("wheel_1R", b + r + 0.02, 0.0, r, 0.14)
    rider(-0.15, 0.85)
    box("lamp_front_0", f - 0.42, f - 0.3, -0.08, 0.08, 0.85, 0.95, "lamp_front", 0.02)
    box("lamp_brake_0", b + 0.15, b + 0.25, -0.08, 0.08, 0.72, 0.8, "lamp_brake", 0.02)


def bicycle_rider():
    L, r = 1.8, 0.34
    f, b = L / 2, -L / 2
    for k, (u0, z0, u1, z1) in enumerate(((b + r, r, 0.0, 0.85), (0.0, 0.85, f - r, r), (b + r, r, f - r - 0.1, 0.85))):
        n = math.hypot(u1 - u0, z1 - z0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=n, location=(0, -(u0 + u1) / 2, (z0 + z1) / 2),
                                            rotation=(math.atan2(u1 - u0, z1 - z0), 0, 0))  # fmt: skip
        tube = bpy.context.active_object
        tube.name = f"frame_{k}"
        mat(tube, "paint")
    wheel("wheel_0F", f - r, 0.0, r, 0.05)
    wheel("wheel_1R", b + r, 0.0, r, 0.05)
    rider(-0.1, 0.95, lean=0.2)


def pedestrian():
    box("legs", -0.12, 0.12, -0.17, 0.17, 0.0, 0.85, "cloth", 0.06)
    box("torso", -0.14, 0.14, -0.22, 0.22, 0.85, 1.45, "cloth", 0.09)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0, 0, 1.6), segments=20, ring_count=12)
    head = bpy.context.active_object
    head.name = "head"
    mat(head, "skin")
    finish(head)


# ------------------------------------------------------------------ road furniture
def cone():
    box("base", -0.2, 0.2, -0.2, 0.2, 0.0, 0.04, "cone", 0.01)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.16, radius2=0.03, depth=0.66, location=(0, 0, 0.37))
    c = bpy.context.active_object
    c.name = "cone"
    mat(c, "cone")
    finish(c)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.115, depth=0.1, location=(0, 0, 0.42))
    band = bpy.context.active_object
    band.name = "band"
    mat(band, "reflective")


def signal_head():
    """Three lenses plus a green arrow lens (lit by state), facing traffic along glTF +Z; 1.3 m tall."""
    box("housing", -0.18, 0.0, -0.22, 0.22, 0.0, 1.2, "housing", 0.04)
    box("backplate", -0.2, -0.18, -0.38, 0.38, -0.1, 1.3, "housing", 0.02)
    for k, (z, lens) in enumerate(((0.98, "lens_red"), (0.6, "lens_yellow"), (0.22, "lens_green"))):
        cylinder(lens, 0.15, 0.04, (0, -0.02, z), (math.pi / 2, 0, 0), lens, 28)
        box(f"visor_{k}", -0.02, 0.2, -0.17, 0.17, z + 0.15, z + 0.18, "housing", 0.01)
    box("arrow_housing", -0.18, 0.0, 0.22, 0.6, 0.0, 0.42, "housing", 0.03)
    cylinder("lens_arrow", 0.13, 0.04, (0.41, -0.02, 0.21), (math.pi / 2, 0, 0), "lens_arrow", 28)


def regular_polygon(name: str, sides: int, radius: float, z: float, material: str, rot0: float, thick: float = 0.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=radius, depth=thick, location=(0, 0, z),
                                        rotation=(math.pi / 2, rot0, 0))  # fmt: skip
    obj = bpy.context.active_object
    obj.name = name
    mat(obj, material)
    return obj


def stop_sign():
    cylinder("pole", 0.035, 2.4, (0, 0.03, 1.2), (0, 0, 0), "pole", 12)
    regular_polygon("plate_border", 8, 0.39, 2.1, "sign_white", math.pi / 8)
    plate = regular_polygon("plate", 8, 0.36, 2.1, "sign_red", math.pi / 8, 0.03)
    plate.location.y -= 0.004


def yield_sign():
    cylinder("pole", 0.035, 2.3, (0, 0.03, 1.15), (0, 0, 0), "pole", 12)
    regular_polygon("plate_border", 3, 0.52, 2.0, "sign_red", math.pi, 0.02)
    inner = regular_polygon("plate", 3, 0.32, 2.0, "sign_white", math.pi, 0.03)
    inner.location.y -= 0.004


MODELS = {
    "sedan": sedan, "suv": suv, "pickup": pickup, "van": van, "box_truck": box_truck,
    "semi_tractor": semi_tractor, "semi_trailer": semi_trailer, "bus": bus, "motorcycle": motorcycle,
    "bicycle_rider": bicycle_rider, "pedestrian": pedestrian, "cone": cone, "signal_head": signal_head,
    "stop_sign": stop_sign, "yield_sign": yield_sign,
}  # fmt: skip


def export(out: Path, name: str) -> None:
    bpy.ops.export_scene.gltf(
        filepath=str(out / f"{name}.glb"), export_format="GLB", export_apply=True, export_yup=True,
        export_materials="EXPORT", export_normals=True, export_texcoords=False, export_cameras=False,
        export_lights=False,
    )  # fmt: skip


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out = Path(argv[0] if argv else "frontend/public/models/crashlens").resolve()
    only = set(argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    for name, build in MODELS.items():
        if only and name not in only:
            continue
        reset()
        build()
        export(out, name)
        print("wrote", out / f"{name}.glb")


main()
