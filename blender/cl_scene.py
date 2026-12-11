"""CrashLens Blender library: procedural vehicles, road templates, traffic signals and animation.

Runs inside Blender's Python (bpy). Scene coordinates are the CrashLens contract: x east, y north, metres,
heading = atan2(vy, vx). Blender is Z-up with the same X/Y, so a track sample maps straight onto
(location.x, location.y, rotation_euler.z = heading). Vehicles are modelled with +X as the front.

Used by render_dashcam.py (synthetic test footage), render_scene.py (realistic replay render) and
export_models.py (glTF models for the web viewer).
"""

from __future__ import annotations

import math
import random

import bmesh
import bpy
from mathutils import Vector

LANE_W = 3.66
EXTENT = 260.0


# ------------------------------------------------------------------ housekeeping
def reset() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def hex_rgba(h: str, a: float = 1.0) -> tuple[float, float, float, float]:
    h = h.lstrip("#")
    srgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], a)


def _bsdf(mat: bpy.types.Material):
    return mat.node_tree.nodes["Principled BSDF"]


def material(
    name: str, color, metallic=0.0, roughness=0.5, coat=0.0, emission=None, strength=0.0, transmission=0.0
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except (AttributeError, TypeError):
        pass
    rgba = hex_rgba(color) if isinstance(color, str) else color
    b = _bsdf(mat)
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        b.inputs["Emission Color"].default_value = hex_rgba(emission) if isinstance(emission, str) else emission
        b.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = rgba
    return mat


def textured(
    name: str, dark: str, light: str, scale: float, roughness: float = 0.9, bump: float = 0.3, patch: str | None = None
) -> bpy.types.Material:
    """Procedural ground material (noise speckle + optional large patches): gives optical flow texture."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = material(name, dark, roughness=roughness)
    nt = mat.node_tree
    b = _bsdf(mat)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hex_rgba(dark)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = hex_rgba(light)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    out = ramp.outputs["Color"]
    if patch:
        big = nt.nodes.new("ShaderNodeTexNoise")
        big.inputs["Scale"].default_value = 0.12
        nt.links.new(coord.outputs["Object"], big.inputs["Vector"])
        mask = nt.nodes.new("ShaderNodeValToRGB")
        mask.color_ramp.elements[0].position = 0.55
        mask.color_ramp.elements[1].position = 0.62
        nt.links.new(big.outputs["Fac"], mask.inputs["Fac"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[7].default_value = hex_rgba(patch)
        nt.links.new(mask.outputs["Color"], mix.inputs[0])
        nt.links.new(out, mix.inputs[6])
        out = mix.outputs[2]
    nt.links.new(out, b.inputs["Base Color"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    nt.links.new(noise.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return mat


def mesh_object(name: str, verts, faces, mat, parent=None, smooth=False) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def box_obj(name, cx, cy, cz, sx, sy, sz, mat, parent=None, rot_z=0.0) -> bpy.types.Object:
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_object(name, v, f, mat, parent)
    ob.location = (cx, cy, cz)
    ob.rotation_euler.z = rot_z
    return ob


def cylinder(name, radius, depth, mat, segments=24, parent=None) -> bpy.types.Object:
    """Cylinder along local Z, centred on the origin."""
    v, f = [], []
    for k in range(segments):
        a = 2 * math.pi * k / segments
        v += [
            (radius * math.cos(a), radius * math.sin(a), -depth / 2),
            (radius * math.cos(a), radius * math.sin(a), depth / 2),
        ]
    for k in range(segments):
        a, b = 2 * k, 2 * ((k + 1) % segments)
        f.append((a, b, b + 1, a + 1))
    f.append(tuple(2 * k for k in reversed(range(segments))))
    f.append(tuple(2 * k + 1 for k in range(segments)))
    return mesh_object(name, v, f, mat, parent, smooth=True)


def bevel(ob, width=0.04, segments=3) -> None:
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    for p in ob.data.polygons:
        p.use_smooth = True
    try:
        ob.modifiers.new("wn", "WEIGHTED_NORMAL")
    except RuntimeError:
        pass


# ------------------------------------------------------------------ vehicles
# Lofted bodies: cross-sections ("stations") along the car, rear (fx=0) to front (fx=1), smoothed by subdivision.
# Station columns: fx, bottom z, belt-line z, top z (deck or roof), half-width at the body, half-width at the top.
# Interval kinds (between consecutive base stations) decide where glass and pillars go:
#   deck = painted top, wshield = windshield, rglass = rear glass, roof = side windows + painted roof,
#   bpillar = painted pillar between the door windows.
PROFILES = {
    "car": dict(
        L=4.6,
        W=1.82,
        wheel_r=0.33,
        axles=(0.18, 0.79),
        stations=[
            (0.00, 0.34, 0.60, 0.66, 0.78, 0.66),
            (0.025, 0.26, 0.78, 0.88, 0.88, 0.80),
            (0.10, 0.23, 0.86, 0.97, 0.905, 0.84),
            (0.21, 0.23, 0.90, 1.00, 0.91, 0.84),
            (0.38, 0.23, 0.93, 1.40, 0.91, 0.69),
            (0.50, 0.23, 0.94, 1.44, 0.91, 0.70),
            (0.53, 0.23, 0.94, 1.44, 0.91, 0.70),
            (0.64, 0.23, 0.94, 1.41, 0.91, 0.69),
            (0.79, 0.23, 0.91, 0.99, 0.91, 0.84),
            (0.92, 0.25, 0.84, 0.88, 0.89, 0.78),
            (0.975, 0.29, 0.72, 0.76, 0.85, 0.70),
            (1.00, 0.36, 0.60, 0.65, 0.76, 0.60),
        ],
        kinds=["deck", "deck", "deck", "rglass", "roof", "bpillar", "roof", "wshield", "deck", "deck", "deck"],
    ),
    "suv": dict(
        L=4.8,
        W=1.92,
        wheel_r=0.38,
        axles=(0.18, 0.80),
        stations=[
            (0.00, 0.42, 0.95, 1.05, 0.90, 0.80),
            (0.02, 0.36, 1.05, 1.62, 0.94, 0.80),
            (0.06, 0.32, 1.08, 1.74, 0.955, 0.80),
            (0.30, 0.30, 1.10, 1.77, 0.96, 0.80),
            (0.50, 0.30, 1.11, 1.77, 0.96, 0.80),
            (0.53, 0.30, 1.11, 1.77, 0.96, 0.80),
            (0.68, 0.30, 1.11, 1.73, 0.96, 0.79),
            (0.80, 0.30, 1.10, 1.17, 0.96, 0.88),
            (0.93, 0.32, 1.04, 1.07, 0.95, 0.84),
            (1.00, 0.42, 0.86, 0.92, 0.86, 0.70),
        ],
        kinds=["deck", "rglass", "roof", "roof", "bpillar", "roof", "wshield", "deck", "deck"],
    ),
    "pickup": dict(
        L=5.8,
        W=2.0,
        wheel_r=0.40,
        axles=(0.17, 0.80),
        stations=[
            (0.00, 0.48, 1.08, 1.12, 0.96, 0.92),
            (0.02, 0.40, 1.12, 1.16, 1.00, 0.96),
            (0.36, 0.40, 1.14, 1.18, 1.00, 0.96),
            (0.39, 0.40, 1.15, 1.84, 1.00, 0.86),
            (0.52, 0.40, 1.15, 1.88, 1.00, 0.86),
            (0.55, 0.40, 1.15, 1.88, 1.00, 0.86),
            (0.64, 0.40, 1.15, 1.85, 1.00, 0.85),
            (0.76, 0.40, 1.13, 1.20, 1.00, 0.92),
            (0.94, 0.42, 1.10, 1.13, 0.99, 0.90),
            (1.00, 0.50, 0.96, 1.00, 0.92, 0.80),
        ],
        kinds=["deck", "deck", "rglass", "roof", "bpillar", "roof", "wshield", "deck", "deck"],
    ),
}
# Closest detailed profile for each vehicle type id (backend/crashlens/vehicle_types.yaml); the size always comes from
# the scene, so only the body shape is approximate.
for _alias, _src in (
    ("truck", "pickup"),
    ("bus", "suv"),
    ("motorcycle", "car"),
    ("compact_sedan", "car"),
    ("van", "suv"),
    ("box_truck", "pickup"),
    ("semi_tractor", "pickup"),
    ("semi_trailer", "pickup"),
):
    PROFILES[_alias] = PROFILES[_src]


def _station_at(prof: dict, fx: float) -> tuple:
    st = prof["stations"]
    for a, b in zip(st, st[1:]):
        if a[0] <= fx <= b[0]:
            k = 0.0 if b[0] == a[0] else (fx - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * k for i in range(6))
    return st[0] if fx < st[0][0] else st[-1]


def _kind_at(prof: dict, fx: float) -> str:
    st = prof["stations"]
    for (a, b), kind in zip(zip(st, st[1:]), prof["kinds"]):
        if a[0] <= fx <= b[0]:
            return kind
    return "deck"


def _ring(L: float, W: float, prof: dict, fx: float, arch: float | None) -> list[tuple[float, float, float]]:
    """Cross-section at fx: 14 points, bottom centre -> right side -> top centre -> left side."""
    _, bot, belt, top, hw_f, hwt_f = _station_at(prof, fx)
    hw, hwt = hw_f * W / 2 / max(s[4] for s in prof["stations"]), hwt_f * W / 2 / max(s[4] for s in prof["stations"])
    lo = bot + 0.35 * (belt - bot)
    rocker = bot
    if arch is not None:  # wheel arch: lift the outer lower edge over the tyre
        rocker = max(bot, arch)
        lo = max(lo, min(arch + 0.04, belt - 0.12))
    shoulder = top - min(0.12, 0.3 * max(0.02, top - belt))
    right = [
        (hw * 0.90, rocker),
        (hw, lo),
        (hw, belt - 0.05),
        (hw * 0.985, belt),
        (hwt, shoulder),
        (hwt * 0.72, top),
    ]
    x = (fx - 0.5) * L
    pts = (
        [(x, 0.0, bot)]
        + [(x, y, z) for y, z in right]
        + [(x, 0.0, top + 0.01)]
        + [(x, -y, z) for y, z in reversed(right)]
    )
    return pts


def _lathe(name, profile, segments, mat, parent, closed=True, smooth=True) -> bpy.types.Object:
    """Surface of revolution about local Y: profile is [(radius, y)]."""
    v, f = [], []
    m = len(profile)
    for k in range(segments):
        a = 2 * math.pi * k / segments
        for r, y in profile:
            v.append((r * math.cos(a), y, r * math.sin(a)))
    for k in range(segments):
        k2 = (k + 1) % segments
        for j in range(m if closed else m - 1):
            j2 = (j + 1) % m
            f.append((k * m + j, k2 * m + j, k2 * m + j2, k * m + j2))
    return mesh_object(name, v, f, mat, parent, smooth=smooth)


def _subsurf(ob, levels=2) -> None:
    m = ob.modifiers.new("subd", "SUBSURF")
    m.levels = levels
    m.render_levels = levels
    for p in ob.data.polygons:
        p.use_smooth = True


def make_vehicle(vtype: str, color: str, name: str, size=None) -> bpy.types.Object:
    """A detailed vehicle rooted at an empty on the ground under its centre, front along +X."""
    prof = PROFILES.get(vtype, PROFILES["car"])
    L, W = (float(size[0]), float(size[1])) if size else (prof["L"], prof["W"])
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = 1.0
    root["vtype"] = vtype if vtype in PROFILES else "car"
    bpy.context.scene.collection.objects.link(root)

    paint = material(f"Paint_{name}", color, metallic=0.55, roughness=0.22, coat=1.0)
    b = _bsdf(paint)
    b.inputs["Coat Roughness"].default_value = 0.03
    glass = material("Glass", "#06090d", roughness=0.03, coat=1.0)
    trim = material("Trim", "#141619", roughness=0.55)
    chrome = material("Chrome", "#c9ced4", metallic=1.0, roughness=0.12)
    rubber = material("Rubber", "#101010", roughness=0.9)
    rim_m = material("Rim", "#b8bec6", metallic=1.0, roughness=0.22)
    disc = material("BrakeDisc", "#4b4f55", metallic=0.8, roughness=0.45)
    head = material("Headlight", "#e8eef5", emission="#fff6e0", strength=8.0, roughness=0.05)
    tail = material("Taillight", "#5c0b0b", emission="#ff1a10", strength=5.0, roughness=0.1)
    plate = material("Plate", "#eef0f2", roughness=0.4)
    mats = [paint, glass, trim]  # material slots on the body: 0 paint, 1 glass, 2 trim

    # --- stations: the base table plus extra sections around each axle for the wheel arches
    r = prof["wheel_r"] * (L / prof["L"]) ** 0.3
    xs = {s[0] for s in prof["stations"]}
    for ax in prof["axles"]:
        for d in (-1.25, -1.0, -0.7, -0.35, 0.0, 0.35, 0.7, 1.0, 1.25):
            fx = ax + d * r / L
            if 0.01 < fx < 0.99:
                xs.add(round(fx, 4))
    xs = sorted(xs)

    def arch_at(fx: float) -> float | None:
        best = None
        for ax in prof["axles"]:
            dx = (fx - ax) * L
            R = 1.18 * r
            if abs(dx) < R:
                z = r + math.sqrt(R * R - dx * dx) * 0.95
                best = z if best is None else max(best, z)
        return best

    rings = [_ring(L, W, prof, fx, arch_at(fx)) for fx in xs]
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces, face_mat = [], []
    for i in range(len(rings) - 1):
        kind = _kind_at(prof, (xs[i] + xs[i + 1]) / 2)
        for j in range(n):
            j2 = (j + 1) % n
            faces.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j2, i * n + j2))
            # segment j runs from ring point j to j+1: 0 underbody, 1 rocker, 2-3 door, 4 side window band,
            # 5-6 top (and mirrored 7-13)
            seg = j if j < 7 else 13 - j
            if seg == 0:
                m = 2
            elif seg == 1:
                m = 2 if kind == "deck" and (xs[i] < 0.06 or xs[i] > 0.94) else 0
            elif seg == 4:
                m = 1 if kind in ("roof", "wshield") else 0
            elif seg == 6:
                m = 1 if kind in ("wshield", "rglass") else 0
            else:
                m = 0
            face_mat.append(m)

    # End caps: two inset rings stepping toward the centre, then a small n-gon, so subdivision stays smooth
    # (a single 14-sided cap wrinkles).
    def cap(ring_idx: int, direction: float) -> None:
        base = ring_idx * n
        ring = rings[ring_idx]
        cy = 0.0
        cz = sum(p[2] for p in ring) / n
        prev = list(range(base, base + n))
        for step, (k, dx) in enumerate(((0.62, 0.025), (0.25, 0.035))):
            start = len(verts)
            for x, y, z in ring:
                verts.append((x + direction * dx, cy + (y - cy) * k, cz + (z - cz) * k))
            cur = list(range(start, start + n))
            for j in range(n):
                j2 = (j + 1) % n
                quad = (prev[j], prev[j2], cur[j2], cur[j])
                faces.append(quad if direction > 0 else tuple(reversed(quad)))
                face_mat.append(0)
            prev = cur
        faces.append(tuple(prev) if direction > 0 else tuple(reversed(prev)))
        face_mat.append(0)

    cap(len(rings) - 1, 1.0)
    cap(0, -1.0)
    me = bpy.data.meshes.new(f"{name}_body")
    me.from_pydata(verts, [], faces)
    me.update()
    body = bpy.data.objects.new(f"{name}_body", me)
    for mt in mats:
        body.data.materials.append(mt)
    for poly, mi in zip(body.data.polygons, face_mat):
        poly.material_index = mi
    bpy.context.scene.collection.objects.link(body)
    body.parent = root
    # Character lines: crease the end caps, belt line, roof rail and rocker so subdivision keeps them crisp.
    crease_pts = {3: 0.75, 10: 0.75, 4: 0.55, 9: 0.55, 1: 0.6, 12: 0.6}
    rows = len(rings)
    edge_crease = {}
    for i in range(rows - 1):
        for j, c in crease_pts.items():
            edge_crease[tuple(sorted((i * n + j, (i + 1) * n + j)))] = c
    for j in range(n):
        for i in (0, rows - 1):
            edge_crease[tuple(sorted((i * n + j, i * n + (j + 1) % n)))] = 0.9
    try:
        attr = me.attributes.get("crease_edge") or me.attributes.new("crease_edge", "FLOAT", "EDGE")
        for e in me.edges:
            attr.data[e.index].value = edge_crease.get(tuple(sorted(e.vertices)), 0.0)
    except (AttributeError, RuntimeError, TypeError):
        pass
    _subsurf(body, 2)

    # --- wheels: lathed tyre with rounded sidewalls, 5-spoke alloy, brake disc; hub empties spin about Y
    tw = 0.24 * (W / 1.82)
    rr = 0.64 * r
    tyre = [
        (rr, -tw / 2),
        (r - 0.045, -tw / 2),
        (r - 0.012, -tw / 2 + 0.03),
        (r, -tw / 2 + 0.07),
        (r, tw / 2 - 0.07),
        (r - 0.012, tw / 2 - 0.03),
        (r - 0.045, tw / 2),
        (rr, tw / 2),
    ]
    for fx in prof["axles"]:
        for sgn in (1, -1):
            hub = bpy.data.objects.new(f"{name}_wheel_{fx}_{sgn}", None)
            bpy.context.scene.collection.objects.link(hub)
            hub.parent = root
            hub.location = ((fx - 0.5) * L, sgn * (W / 2 - tw / 2 - 0.03), r)
            t = _lathe(f"{name}_tyre_{fx}_{sgn}", [(rad, y * sgn) for rad, y in tyre], 36, rubber, hub)
            _subsurf(t, 1)
            face = sgn * (tw / 2 - 0.035)
            _lathe(
                f"{name}_rimface_{fx}_{sgn}",
                [(0.02, face), (rr * 0.97, face), (rr, face - sgn * 0.03)],
                32,
                rim_m,
                hub,
                closed=False,
            )
            bd = _lathe(
                f"{name}_disc_{fx}_{sgn}",
                [(0.0, face - sgn * 0.09), (rr * 0.78, face - sgn * 0.09)],
                24,
                disc,
                hub,
                closed=False,
            )
            del bd
            for k in range(5):
                a = 2 * math.pi * k / 5
                sp = box_obj(
                    f"{name}_spoke_{fx}_{sgn}_{k}", 0, face + sgn * 0.012, 0, rr * 0.95, 0.03, 0.07, rim_m, hub
                )
                sp.rotation_euler = (0.0, a, 0.0)
                sp.location = (math.cos(a) * rr * 0.47, face + sgn * 0.012, math.sin(a) * rr * 0.47)
            cap = cylinder(f"{name}_cap_{fx}_{sgn}", 0.07, 0.03, chrome, 16, hub)
            cap.rotation_euler.x = math.pi / 2
            cap.location = (0, face + sgn * 0.02, 0)

    # --- lights, grille, plates, mirrors, handles
    st_f = _station_at(prof, 0.985)
    st_r = _station_at(prof, 0.012)
    hw_scale = W / 2 / max(s[4] for s in prof["stations"])
    front, back = L / 2, -L / 2
    hz = st_f[2] - 0.07
    for sgn in (1, -1):
        hl = box_obj(
            f"{name}_head{sgn}", front + 0.02, sgn * (st_f[4] * hw_scale - 0.36), hz, 0.1, 0.42, 0.15, head, root
        )
        _subsurf(hl, 1)
        tl = box_obj(
            f"{name}_tail{sgn}",
            back - 0.02,
            sgn * (st_r[4] * hw_scale - 0.32),
            st_r[2] - 0.07,
            0.1,
            0.42,
            0.15,
            tail,
            root,
        )
        _subsurf(tl, 1)
    box_obj(f"{name}_grille", front + 0.05, 0, hz - 0.1, 0.04, W * 0.4, 0.2, trim, root)
    for k in range(4):
        box_obj(f"{name}_slat{k}", front + 0.072, 0, hz - 0.18 + k * 0.055, 0.01, W * 0.38, 0.012, chrome, root)
    box_obj(f"{name}_plate_f", front + 0.075, 0, st_f[1] + 0.12, 0.02, 0.52, 0.12, plate, root)
    box_obj(f"{name}_bumper_f", front + 0.045, 0, st_f[1] + 0.05, 0.08, W * 0.8, 0.12, trim, root)
    box_obj(f"{name}_bumper_r", back - 0.045, 0, st_r[1] + 0.05, 0.08, W * 0.8, 0.12, trim, root)
    box_obj(f"{name}_plate_r", back - 0.075, 0, st_r[1] + 0.25, 0.02, 0.52, 0.12, plate, root)
    ws = next(
        (s for s, kd in zip(prof["stations"], prof["kinds"]) if kd == "wshield"),
        prof["stations"][len(prof["stations"]) // 2],
    )
    mx = (ws[0] - 0.5) * L - 0.05
    for sgn in (1, -1):
        y0 = sgn * (ws[4] * hw_scale)
        box_obj(f"{name}_mstalk{sgn}", mx, y0 + sgn * 0.06, ws[2] + 0.05, 0.06, 0.12, 0.03, trim, root)
        mh = box_obj(f"{name}_mirror{sgn}", mx, y0 + sgn * 0.15, ws[2] + 0.1, 0.1, 0.16, 0.12, paint, root)
        _subsurf(mh, 1)
        for fx_h in (0.47, 0.30):
            stt = _station_at(prof, fx_h)
            box_obj(
                f"{name}_handle{sgn}{fx_h}",
                (fx_h - 0.5) * L,
                sgn * (stt[4] * hw_scale + 0.012),
                stt[2] - 0.1,
                0.16,
                0.02,
                0.035,
                chrome,
                root,
            )
    return root


def vehicle_parts(root) -> list[bpy.types.Object]:
    out, stack = [], list(root.children)
    while stack:
        o = stack.pop()
        out.append(o)
        stack.extend(o.children)
    return out


# ------------------------------------------------------------------ road
def _stripe(name, cx, cy, sx, sy, mat, z=0.012):
    return box_obj(name, cx, cy, z, sx, sy, 0.006, mat)


def _dashes(axis, offset, lo, hi, mat, dash=3.05, gap=9.14, width=0.12, skip=None, tag="d"):
    p, k = lo, 0
    while p < hi:
        mid = p + dash / 2
        if not (skip and skip[0] < mid < skip[1]):
            if axis == "y":
                _stripe(f"{tag}{k}", offset, mid, width, dash, mat)
            else:
                _stripe(f"{tag}{k}", mid, offset, dash, width, mat)
        p += dash + gap
        k += 1


def _long_stripe(tag, axis, offset, segs, width, mat):
    for i, (a, b) in enumerate(segs):
        ln, c = b - a, (a + b) / 2
        if axis == "y":
            _stripe(f"{tag}{i}", offset, c, width, ln, mat)
        else:
            _stripe(f"{tag}{i}", c, offset, ln, width, mat)


def build_road(road: dict, seed: int = 7, scenery: bool = True) -> None:
    """Procedural road from a template (matches the web viewer's Road.tsx geometry)."""
    random.seed(seed)
    template = road["template"]
    lanes = int(road.get("lanes_per_dir", 1))
    lw = float(road.get("lane_width_m", LANE_W))
    off = float(road.get("stop_line_offset_m", 7.5))
    half = lanes * lw
    inter = template.startswith("intersection") or template == "t_junction"

    asphalt = textured("Asphalt", "#2a2c2f", "#3e4044", 900.0, roughness=0.92, bump=0.25, patch="#232427")
    concrete = textured("Concrete", "#8d8a84", "#b4b0a8", 160.0, roughness=0.85, bump=0.2)
    grass = textured("Grass", "#2f4a22", "#5b7a35", 60.0, roughness=1.0, bump=0.4, patch="#4a3b28")
    white = material("LineWhite", "#f2f2ee", roughness=0.6)
    yellow = material("LineYellow", "#f2c21b", roughness=0.6)

    box_obj("ground", 0, 0, -0.06, EXTENT * 2.4, EXTENT * 2.4, 0.1, grass)
    box_obj("road_ns", 0, 0, -0.005, half * 2, EXTENT * 2, 0.02, asphalt)
    if inter:
        box_obj("road_ew", 0, 0, -0.004, EXTENT * 2, half * 2, 0.02, asphalt)

    skip = (-off - 0.5, off + 0.5) if inter else None
    segs = [(-EXTENT, skip[0]), (skip[1], EXTENT)] if skip else [(-EXTENT, EXTENT)]
    for axis in ("y", "x") if inter else ("y",):
        # Centre: dashed yellow on one-lane roads (a 12.19 m length reference for calibration), else double yellow.
        if lanes == 1:
            _dashes(axis, 0.0, -EXTENT, EXTENT, yellow, skip=skip, tag=f"cy{axis}")
        else:
            for o in (-0.1, 0.1):
                _long_stripe(f"dy{axis}{o}", axis, o, segs, 0.1, yellow)
            for k in range(1, lanes):
                for sgn in (1, -1):
                    _dashes(axis, sgn * k * lw, -EXTENT, EXTENT, white, skip=skip, tag=f"lw{axis}{k}{sgn}")
        for sgn in (1, -1):
            _long_stripe(f"edge{axis}{sgn}", axis, sgn * half, segs, 0.12, white)

    if inter:
        _stripe("stop_n", half / 2, -off, half, 0.45, white)
        _stripe("stop_s", -half / 2, off, half, 0.45, white)
        _stripe("stop_e", -off, -half / 2, 0.45, half, white)
        _stripe("stop_w", off, half / 2, 0.45, half, white)
        cw = off - 2.2
        for k in range(int(half * 2 / 0.9)):
            p = -half + 0.45 + k * 0.9
            for sgn in (1, -1):
                _stripe(f"cw_y{k}{sgn}", p, sgn * cw, 0.5, 2.6, white)
                _stripe(f"cw_x{k}{sgn}", sgn * cw, p, 2.6, 0.5, white)

    # Sidewalks along every arm (raised 15 cm: the curb).
    sw = 2.4
    if inter:
        ln = EXTENT - half
        for sgn in (1, -1):
            c = sgn * (half + ln / 2)
            for side in (1, -1):
                e = side * (half + sw / 2)
                box_obj(f"swy{sgn}{side}", e, c, 0.07, sw, ln, 0.15, concrete)
                box_obj(f"swx{sgn}{side}", c, e, 0.07, ln, sw, 0.15, concrete)
        for sx in (1, -1):
            for sy in (1, -1):
                box_obj(f"corner{sx}{sy}", sx * (half + sw / 2), sy * (half + sw / 2), 0.07, sw, sw, 0.15, concrete)
    else:
        for side in (1, -1):
            box_obj(f"sw{side}", side * (half + sw / 2), 0, 0.07, sw, EXTENT * 2, 0.15, concrete)

    if scenery:
        _scenery(half, sw, inter)


def _icosphere(name, radius, mat) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    for v in bm.verts:
        v.co *= random.uniform(0.85, 1.12)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _scenery(half: float, sw: float, inter: bool) -> None:
    """Buildings, street trees and light poles along each arm (texture for the eye and for optical flow)."""
    facades = ["#9b8b7a", "#b9a58c", "#6f7782", "#a47a63", "#c9c2b6", "#7d6a5a", "#58606b"]
    roof = material("Roof", "#3b3d40", roughness=0.9)
    win = material("Window", "#1c2733", metallic=0.2, roughness=0.15)
    trunk = material("Trunk", "#4a3527", roughness=0.9)
    leaves = textured("Leaves", "#22401c", "#3f6b2a", 8.0, roughness=0.9, bump=0.6)
    pole_mat = material("PoleGrey", "#6b7280", metallic=0.6, roughness=0.4)
    k = 0
    arms = [("y", 1), ("y", -1), ("x", 1), ("x", -1)] if inter else [("y", 0)]
    for axis, sgn in arms:
        for side in (1, -1):
            p = half + sw + 10 if inter else -EXTENT + 10
            while p < EXTENT - 30:
                depth, width, height = random.uniform(10, 18), random.uniform(12, 24), random.uniform(5, 22)
                setback = half + sw + random.uniform(5, 14) + depth / 2
                cpos = sgn * (p + width / 2) if inter else p + width / 2
                x, y = (side * setback, cpos) if axis == "y" else (cpos, side * setback)
                sx, sy = (depth, width) if axis == "y" else (width, depth)
                fac = textured(
                    f"Facade{k % len(facades)}", facades[k % len(facades)], "#d6d0c4", 30.0, roughness=0.85, bump=0.1
                )
                box_obj(f"bldg{k}", x, y, height / 2, sx, sy, height, fac)
                box_obj(f"roof{k}", x, y, height + 0.15, sx + 0.3, sy + 0.3, 0.3, roof)
                for fl in range(1, int(height // 3.2)):
                    if axis == "y":
                        box_obj(f"win{k}_{fl}", x - side * (sx / 2 + 0.02), y, fl * 3.2, 0.06, sy * 0.8, 1.3, win)
                    else:
                        box_obj(f"win{k}_{fl}", x, y - side * (sy / 2 + 0.02), fl * 3.2, sx * 0.8, 0.06, 1.3, win)
                tpos = cpos + random.uniform(-3, 3)
                tx, ty = (side * (half + sw + 1.6), tpos) if axis == "y" else (tpos, side * (half + sw + 1.6))
                t = cylinder(f"trunk{k}", 0.18, 3.0, trunk, 10)
                t.location = (tx, ty, 1.5)
                crown = _icosphere(f"crown{k}", random.uniform(1.8, 2.8), leaves)
                crown.location = (tx, ty, random.uniform(4.0, 5.0))
                if k % 2 == 0:
                    lp = cylinder(f"lamp{k}", 0.09, 8.0, pole_mat, 10)
                    lx, ly = (
                        (side * (half + 0.6), cpos - width / 2)
                        if axis == "y"
                        else (cpos - width / 2, side * (half + 0.6))
                    )
                    lp.location = (lx, ly, 4.0)
                p += width + random.uniform(2, 8)
                k += 1


# ------------------------------------------------------------------ signals and signs
LAMP_COLORS = {"red": "#ff2a1a", "yellow": "#ffb300", "green": "#18e07a"}


def make_signal(name: str, corner: tuple[float, float], head: tuple[float, float], facing: float) -> dict:
    """Mast-arm signal: pole at `corner`, head hung over the lane at `head`, lenses pointing along heading
    `facing` (toward the approaching driver). Returns the lamp materials by colour."""
    pole_mat = material("SignalPole", "#5b6168", metallic=0.7, roughness=0.35)
    housing = material("SignalHousing", "#1a1c1f", roughness=0.5)
    backplate = material("Backplate", "#0c0d0f", roughness=0.7)
    pole = cylinder(f"{name}_pole", 0.14, 6.4, pole_mat, 14)
    pole.location = (corner[0], corner[1], 3.2)
    dx, dy = head[0] - corner[0], head[1] - corner[1]
    box_obj(
        f"{name}_arm",
        (corner[0] + head[0]) / 2,
        (corner[1] + head[1]) / 2,
        6.1,
        math.hypot(dx, dy) + 0.3,
        0.14,
        0.14,
        pole_mat,
        rot_z=math.atan2(dy, dx),
    )
    mats = {}
    for mount, (hx, hy, hz) in (("arm", (head[0], head[1], 5.1)), ("pole", (corner[0], corner[1], 3.3))):
        root = bpy.data.objects.new(f"{name}_{mount}_head", None)
        bpy.context.scene.collection.objects.link(root)
        root.location = (hx, hy, hz)
        root.rotation_euler.z = facing
        box_obj(f"{name}_{mount}_housing", 0, 0, 0, 0.45, 0.5, 1.35, housing, root)
        box_obj(f"{name}_{mount}_back", -0.24, 0, 0, 0.03, 0.85, 1.75, backplate, root)
        for i, key in enumerate(("red", "yellow", "green")):
            m = material(f"{name}_{key}", "#202020", emission=LAMP_COLORS[key], strength=0.0, roughness=0.2)
            mats[key] = m
            lens = cylinder(f"{name}_{mount}_lens_{key}", 0.17, 0.06, m, 20, root)
            lens.rotation_euler.y = math.pi / 2
            lens.location = (0.24, 0, 0.42 - 0.42 * i)
            box_obj(f"{name}_{mount}_visor_{key}", 0.42, 0, 0.42 - 0.42 * i + 0.19, 0.32, 0.42, 0.03, housing, root)
    return mats


def make_stop_sign(name: str, pos: tuple[float, float], facing: float) -> None:
    red = material("StopRed", "#c8102e", roughness=0.4, emission="#c8102e", strength=0.25)
    pole_mat = material("SignPole", "#8a9099", metallic=0.7, roughness=0.4)
    p = cylinder(f"{name}_pole", 0.04, 2.3, pole_mat, 8)
    p.location = (pos[0], pos[1], 1.15)
    root = bpy.data.objects.new(f"{name}_face", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (pos[0], pos[1], 2.35)
    root.rotation_euler.z = facing
    r = 0.38
    v = [
        (0.0, r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4))
        for k in range(8)
    ]
    mesh_object(f"{name}_oct", v, [tuple(range(8))], red, root)


def signal_state_at(states: list[dict], t: float) -> str:
    cur = states[0]["s"] if states else "unknown"
    for s in states:
        if s["t"] <= t:
            cur = s["s"]
    return cur


def animate_signal(mats: dict, states: list[dict], fps: float, frames: int) -> None:
    last = None
    for f in range(1, frames + 1):
        s = signal_state_at(states, (f - 1) / fps)
        if s == last:
            continue
        for key, m in mats.items():
            on = s == key or (s == "green_arrow" and key == "green")
            inp = _bsdf(m).inputs["Emission Strength"]
            if last is not None:
                inp.keyframe_insert("default_value", frame=f - 1)
            inp.default_value = 14.0 if on else 0.0
            inp.keyframe_insert("default_value", frame=f)
        last = s


OPPOSITE = {"green": "red", "green_arrow": "red", "yellow": "red", "red": "green", "unknown": "unknown"}


def place_signals(scene: dict, fps: float, frames: int) -> None:
    """Every approach of a signalised intersection gets a far-side mast arm. Heads for an approach a scene
    signal controls use its states; the rest follow their axis (same axis = same, cross axis = opposite)."""
    road = scene["road"]
    if not road["template"].startswith("intersection_signal"):
        return
    half = int(road.get("lanes_per_dir", 1)) * float(road.get("lane_width_m", LANE_W))
    far, corner, lane_c = half + 8.0, half + 1.4, half / 2
    approaches = {  # approach -> (travel heading, pole corner, head over the approach lanes)
        "N": (math.pi / 2, (corner, far), (lane_c, far)),
        "S": (-math.pi / 2, (-corner, -far), (-lane_c, -far)),
        "E": (0.0, (far, -corner), (far, -lane_c)),
        "W": (math.pi, (-far, corner), (-far, lane_c)),
    }
    veh = {v["id"]: v for v in scene["vehicles"]}

    def axis_of(h: float) -> str:
        return "ns" if abs(math.sin(h)) > abs(math.cos(h)) else "ew"

    def approach_of(h: float) -> str:
        if axis_of(h) == "ns":
            return "N" if math.sin(h) > 0 else "S"
        return "E" if math.cos(h) > 0 else "W"

    explicit: dict[str, list[dict]] = {}
    axis_states: dict[str, list[dict]] = {}
    for s in scene.get("signals", []):
        v = veh.get(s["faces"])
        if not v or not v["track"]:
            continue
        h = v["track"][0]["heading"]
        explicit[approach_of(h)] = s["states"]
        axis_states.setdefault(axis_of(h), s["states"])
    for a, b in (("ns", "ew"), ("ew", "ns")):
        if a in axis_states and b not in axis_states:
            axis_states[b] = [{"t": p["t"], "s": OPPOSITE.get(p["s"], "unknown")} for p in axis_states[a]]
    for key, (h, pole, head) in approaches.items():
        states = explicit.get(key) or axis_states.get(axis_of(h)) or [{"t": 0.0, "s": "unknown"}]
        mats = make_signal(f"sig{key}", pole, head, h + math.pi)
        animate_signal(mats, states, fps, frames)


def place_stop_signs(scene: dict) -> None:
    road = scene["road"]
    if road["template"] != "intersection_stop_4way":
        return
    half = int(road.get("lanes_per_dir", 1)) * float(road.get("lane_width_m", LANE_W))
    off = float(road.get("stop_line_offset_m", 7.5))
    d = half + 1.0
    make_stop_sign("stopN", (d, -off), -math.pi / 2)
    make_stop_sign("stopS", (-d, off), math.pi / 2)
    make_stop_sign("stopE", (-off, -d), math.pi)
    make_stop_sign("stopW", (off, d), 0.0)


# ------------------------------------------------------------------ animation
def pose_at(track: list[dict], t: float) -> dict:
    if t <= track[0]["t"]:
        return dict(track[0])
    if t >= track[-1]["t"]:
        return dict(track[-1])
    lo, hi = 0, len(track) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if track[mid]["t"] <= t:
            lo = mid
        else:
            hi = mid
    a, b = track[lo], track[hi]
    k = (t - a["t"]) / max(1e-9, b["t"] - a["t"])
    dh = (b["heading"] - a["heading"] + math.pi) % (2 * math.pi) - math.pi
    return {
        "x": a["x"] + (b["x"] - a["x"]) * k,
        "y": a["y"] + (b["y"] - a["y"]) * k,
        "heading": a["heading"] + dh * k,
        "speed": a["speed"] + (b["speed"] - a["speed"]) * k,
    }


def animate_vehicle(root, track: list[dict], fps: float, frames: int, t0: float = 0.0) -> None:
    """Keyframe the root on every output frame (track sampled at t0 + (f-1)/fps) and spin the wheels."""
    wheels = [o for o in root.children if "_wheel_" in o.name]
    r = next((PROFILES[k]["wheel_r"] for k in PROFILES if root.get("vtype") == k), 0.34)
    dist, prev, unwrap = 0.0, None, None
    for f in range(1, frames + 1):
        p = pose_at(track, t0 + (f - 1) / fps)
        h = p["heading"]
        if unwrap is not None:
            h = unwrap + ((h - unwrap + math.pi) % (2 * math.pi) - math.pi)
        unwrap = h
        root.location = (p["x"], p["y"], 0.0)
        root.rotation_euler = (0.0, 0.0, h)
        root.keyframe_insert("location", frame=f)
        root.keyframe_insert("rotation_euler", frame=f)
        if prev is not None:
            dist += math.hypot(p["x"] - prev[0], p["y"] - prev[1])
        prev = (p["x"], p["y"])
        for w in wheels:
            w.rotation_euler = (0.0, dist / r, 0.0)
            w.keyframe_insert("rotation_euler", frame=f)
    for ob in [root, *wheels]:
        linear(ob)


def linear(ob) -> None:
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    curves = list(getattr(ad.action, "fcurves", []) or [])
    if not curves:  # Blender 5 layered actions
        for layer in getattr(ad.action, "layers", []):
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


# ------------------------------------------------------------------ world and render
def world_and_sun(sun_elev_deg: float = 38.0, sun_azimuth_deg: float = 215.0) -> None:
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky")
    sc.world = w
    try:
        w.use_nodes = True
    except (AttributeError, TypeError):
        pass
    nt = w.node_tree
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.get("World Output") or nt.nodes.new("ShaderNodeOutputWorld")
    sky = nt.nodes.new("ShaderNodeTexSky")
    for kind in ("MULTIPLE_SCATTERING", "SINGLE_SCATTERING", "HOSEK_WILKIE"):
        try:
            sky.sky_type = kind
            break
        except TypeError:
            continue
    for attr, val in (
        ("sun_elevation", math.radians(sun_elev_deg)),
        ("sun_rotation", math.radians(sun_azimuth_deg)),
        ("altitude", 200.0),
    ):
        if hasattr(sky, attr):
            try:
                setattr(sky, attr, val)
            except (TypeError, AttributeError):
                pass
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 4.2
    sun_data.angle = math.radians(0.6)
    sun = bpy.data.objects.new("Sun", sun_data)
    sc.collection.objects.link(sun)
    el, az = math.radians(sun_elev_deg), math.radians(sun_azimuth_deg)
    toward_sun = Vector((math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el)))
    sun.rotation_euler = toward_sun.to_track_quat("Z", "Y").to_euler()


def render_settings(width: int, height: int, fps: int, frames: int, out_path: str, samples: int = 16) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.frame_start, sc.frame_end = 1, frames
    for attr, val in (("taa_render_samples", samples), ("use_raytracing", True), ("use_shadows", True)):
        try:
            setattr(sc.eevee, attr, val)
        except AttributeError:
            pass
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    ims = sc.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    ff = sc.render.ffmpeg
    ff.format = "MPEG4"
    ff.codec = "H264"
    ff.constant_rate_factor = "HIGH"
    ff.gopsize = 15
    ff.audio_codec = "NONE"
    sc.render.filepath = out_path
