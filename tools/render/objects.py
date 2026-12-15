"""Procedural geometry for the مزادات catalogue.

Built with the data API rather than edit-mode operators, so everything works
headless and deterministically. `lathe()` does most of the heavy lifting:
most auction items (coins, vases, rings, goblets, bottles, watch cases) are
surfaces of revolution, so one well-made profile is a whole object.
"""
import math
import bpy
import bmesh
from mathutils import Vector

import materials as M

TAU = math.pi * 2


# ---------------------------------------------------------------- helpers

def _link(mesh_name, verts, faces):
    me = bpy.data.meshes.new(mesh_name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(mesh_name, me)
    bpy.context.collection.objects.link(ob)
    return recalc(ob)


def recalc(ob):
    """Force every face to point outward.

    Hand-built lathe caps are easy to wind the wrong way, and a reversed
    face on a metal shader renders solid black rather than obviously broken
    — so this is applied to every generated mesh, not just suspect ones.
    """
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    return ob


def smooth(ob, angle=38.0):
    """Angle-based shading: curved walls go smooth, flat caps stay flat.

    Marking every polygon smooth (the obvious approach) makes a coin's flat
    face shade as a dome, because the rim's normals bleed across it.
    """
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    except Exception:
        for poly in ob.data.polygons:
            poly.use_smooth = True
    return ob


def prism(name, pts2d, height, z=0.0):
    """Extrude a closed 2-D outline into a solid with correct winding —
    used for embossed motifs, star points, plaques and signage."""
    n = len(pts2d)
    verts = [(x, y, z) for x, y in pts2d] + [(x, y, z + height) for x, y in pts2d]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    faces.append(tuple(range(n))[::-1])
    faces.append(tuple(range(n, 2 * n)))
    return _link(name, verts, faces)


def bevel(ob, width=0.01, segments=3, angle=math.radians(35)):
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = angle
    m.harden_normals = False
    return ob


def subsurf(ob, levels=2):
    m = ob.modifiers.new("subsurf", "SUBSURF")
    m.levels = m.render_levels = levels
    return ob


def solidify(ob, thickness=0.02):
    m = ob.modifiers.new("solid", "SOLIDIFY")
    m.thickness = thickness
    return ob


def lathe(name, profile, segments=64, close_bottom=True, close_top=True):
    """Revolve a list of (radius, z) points around Z.

    profile runs bottom → top. radius 0 at an end caps it automatically.
    """
    verts, faces = [], []
    n = len(profile)
    for r, z in profile:
        if r <= 1e-6:
            verts.append((0.0, 0.0, z))
        else:
            for s in range(segments):
                a = TAU * s / segments
                verts.append((r * math.cos(a), r * math.sin(a), z))

    # index of the first vertex of each ring
    starts, degen = [], []
    i = 0
    for r, _ in profile:
        starts.append(i)
        if r <= 1e-6:
            degen.append(True)
            i += 1
        else:
            degen.append(False)
            i += segments

    for k in range(n - 1):
        a0, b0 = starts[k], starts[k + 1]
        if degen[k] and degen[k + 1]:
            continue
        if degen[k]:                                    # fan up from a point
            for s in range(segments):
                faces.append((a0, b0 + s, b0 + (s + 1) % segments))
        elif degen[k + 1]:                              # fan down to a point
            for s in range(segments):
                faces.append((a0 + s, b0, a0 + (s + 1) % segments))
        else:
            for s in range(segments):
                s2 = (s + 1) % segments
                faces.append((a0 + s, a0 + s2, b0 + s2, b0 + s))

    if close_bottom and not degen[0]:
        faces.append(tuple(range(starts[0], starts[0] + segments))[::-1])
    if close_top and not degen[-1]:
        faces.append(tuple(range(starts[-1], starts[-1] + segments)))

    return _link(name, verts, faces)


def cube(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    return ob


def cyl(name, r=0.5, depth=1.0, loc=(0, 0, 0), rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=verts, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    return ob


def sphere(name, r=0.5, loc=(0, 0, 0), seg=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=rings)
    ob = bpy.context.active_object
    ob.name = name
    return smooth(ob)


def torus(name, major=0.5, minor=0.1, loc=(0, 0, 0), rot=(0, 0, 0), ms=48, ms2=16):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc,
                                     rotation=rot, major_segments=ms, minor_segments=ms2)
    ob = bpy.context.active_object
    ob.name = name
    return smooth(ob)


def cone(name, r1=0.5, r2=0.0, depth=1.0, loc=(0, 0, 0), rot=(0, 0, 0), verts=48):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, vertices=verts,
                                    location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    return ob


def join(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


# ---------------------------------------------------------------- items
# Each builder returns the list of objects making up the piece.

def coin():
    body = lathe("coin", [
        (0.00, 0.000), (0.92, 0.000), (0.98, 0.028), (1.00, 0.075),
        (0.98, 0.122), (0.92, 0.150), (0.00, 0.150),
    ], segments=96)
    M.assign(body, M.gold("gold_coin"))
    smooth(body, 32)

    rim = torus("coin_rim", major=0.86, minor=0.030, loc=(0, 0, 0.150))
    M.assign(rim, M.gold_worn())

    pts = []
    for i in range(10):
        a = TAU * i / 10 + math.pi / 2
        r = 0.50 if i % 2 == 0 else 0.21
        pts.append((r * math.cos(a), r * math.sin(a)))
    star = prism("coin_star", pts, height=0.045, z=0.148)
    bevel(star, 0.012, 2)
    M.assign(star, M.gold("gold_emboss", (1.0, 0.87, 0.48, 1)))
    return [body, rim, star]


def goldbar():
    bar = cube("bar", (1.5, 0.78, 0.38), loc=(0, 0, 0.19))
    # taper the sides so it reads as a cast ingot, not a brick
    for v in bar.data.vertices:
        if v.co.z > 0:
            v.co.x *= 0.84
            v.co.y *= 0.84
    bevel(bar, 0.035, 3)
    M.assign(bar, M.gold("gold_bar"))
    return [bar]


def diamondring():
    band = torus("band", major=0.62, minor=0.085, loc=(0, 0, 0.62), rot=(math.radians(90), 0, 0))
    M.assign(band, M.gold("gold_band"))

    stone = lathe("stone", [
        (0.00, 0.00), (0.26, 0.22), (0.34, 0.30), (0.30, 0.38), (0.00, 0.40),
    ], segments=16, close_bottom=False)
    stone.location = (0, 0, 0.72)
    M.assign(stone, M.gem("diamond"))

    prongs = []
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        p = cyl(f"prong{i}", r=0.028, depth=0.26,
                loc=(0.29 * math.cos(a), 0.29 * math.sin(a), 0.80), verts=12)
        M.assign(p, M.gold("gold_band"))
        prongs.append(p)
    return [band, stone] + prongs


def watch():
    case = lathe("case", [
        (0.00, 0.00), (0.66, 0.00), (0.70, 0.05), (0.70, 0.17),
        (0.64, 0.21), (0.00, 0.21),
    ], segments=72)
    smooth(case, 32)
    M.assign(case, M.steel("watch_steel"))

    bezel = torus("bezel", major=0.655, minor=0.050, loc=(0, 0, 0.205))
    M.assign(bezel, M.gold("gold_bezel"))

    dial = cyl("dial", r=0.60, depth=0.015, loc=(0, 0, 0.212), verts=72)
    M.assign(dial, M.plastic("dial_face", (0.96, 0.95, 0.91, 1)))

    parts = [case, bezel, dial]

    for i in range(12):
        a = TAU * i / 12
        m = cube(f"mk{i}", (0.028, 0.085, 0.012),
                 loc=(0.46 * math.cos(a), 0.46 * math.sin(a), 0.222), rot=(0, 0, -a))
        M.assign(m, M.dark_metal("mark"))
        parts.append(m)

    h1 = cube("hour", (0.040, 0.34, 0.014), loc=(0, 0.17, 0.230))
    h2 = cube("min", (0.030, 0.50, 0.014), loc=(0.17, -0.10, 0.238), rot=(0, 0, math.radians(-62)))
    pin = cyl("pin", r=0.035, depth=0.03, loc=(0, 0, 0.245), verts=16)
    for h in (h1, h2, pin):
        M.assign(h, M.dark_metal("hand"))
        parts.append(h)

    crown = cyl("crown", r=0.075, depth=0.11, loc=(0.74, 0, 0.11),
                rot=(0, math.radians(90), 0), verts=20)
    M.assign(crown, M.steel("watch_steel"))
    parts.append(crown)

    # straps start AT the case and taper away, so the piece reads as one object
    for sgn in (1, -1):
        for k, (ln, yoff, w, zc) in enumerate([
            (0.34, 0.80, 0.50, 0.150), (0.34, 1.12, 0.44, 0.105), (0.30, 1.40, 0.38, 0.070),
        ]):
            s_ = cube(f"strap{sgn}{k}", (w, ln, 0.075), loc=(0, sgn * yoff, zc))
            bevel(s_, 0.025, 2)
            M.assign(s_, M.leather("watch_strap"))
            parts.append(s_)
        lug = cube(f"lug{sgn}", (0.52, 0.22, 0.10), loc=(0, sgn * 0.66, 0.165))
        bevel(lug, 0.02, 2)
        M.assign(lug, M.steel("watch_steel"))
        parts.append(lug)
    return parts


def vase():
    body = lathe("vase", [
        (0.00, 0.00), (0.40, 0.00), (0.44, 0.05), (0.40, 0.12),
        (0.52, 0.34), (0.66, 0.62), (0.70, 0.86), (0.62, 1.10),
        (0.44, 1.30), (0.34, 1.44), (0.33, 1.56), (0.38, 1.66),
        (0.345, 1.665), (0.295, 1.58), (0.30, 1.44), (0.40, 1.28),
        (0.58, 1.08), (0.64, 0.86), (0.60, 0.62), (0.47, 0.34),
        (0.36, 0.14), (0.00, 0.14),
    ], segments=72, close_bottom=True, close_top=False)
    smooth(body)
    M.assign(body, M.ceramic("vase_glaze"))

    band = torus("vase_band", major=0.695, minor=0.03, loc=(0, 0, 0.86))
    M.assign(band, M.gold("gold_trim"))
    return [body, band]


def chest():
    parts = []
    base = cube("chest_base", (1.5, 0.95, 0.60), loc=(0, 0, 0.30))
    bevel(base, 0.03, 2)
    M.assign(base, M.wood("chest_wood"))
    parts.append(base)

    # lid: a half-barrel. Built as an arc cross-section extruded along the
    # chest's length, then laid down — a rotated lathe gives a blob.
    arc = []
    steps = 28
    for i in range(steps + 1):
        a = math.pi * i / steps
        arc.append((0.752 * math.cos(a), 0.34 * math.sin(a)))
    lid = prism("chest_lid", arc, height=0.95)
    lid.rotation_euler = (math.radians(90), 0, 0)
    lid.location = (0, 0.475, 0.60)
    smooth(lid, 42)
    M.assign(lid, M.wood("chest_wood"))
    parts.append(lid)

    for x in (-0.52, 0.52):
        b = cube(f"band{x}", (0.09, 0.98, 0.62), loc=(x, 0, 0.30))
        M.assign(b, M.gold_worn())
        parts.append(b)

    # Lid straps follow the ARCH (X-Z), so they vary along depth (Y) and stay
    # centred in X. Offsetting them in X instead clones the whole lid sideways
    # and the copies hang off the ends as fins.
    for y in (-0.29, 0.29):
        strap = prism(f"lidband{y}", arc, height=0.085)
        strap.rotation_euler = (math.radians(90), 0, 0)
        strap.location = (0, y + 0.0425, 0.60)
        strap.scale = (1.022, 1.05, 1.0)
        smooth(strap, 42)
        M.assign(strap, M.gold_worn())
        parts.append(strap)

    lock = cube("lock", (0.22, 0.10, 0.26), loc=(0, -0.49, 0.54))
    bevel(lock, 0.02, 2)
    M.assign(lock, M.gold("gold_lock"))
    parts.append(lock)

    # treasure spilling over the rim sells it as full, not as a crate
    for i, (x, y, z, r) in enumerate([
        (-0.30, 0.0, 0.62, 0.13), (0.05, 0.12, 0.64, 0.15), (0.38, -0.08, 0.62, 0.12),
        (-0.05, -0.18, 0.63, 0.11), (0.22, 0.20, 0.61, 0.10),
    ]):
        c = cyl(f"loot{i}", r=r, depth=0.05, loc=(x, y, z), rot=(math.radians(84), 0, i), verts=24)
        smooth(c, 32)
        M.assign(c, M.gold("gold_loot"))
        parts.append(c)
    return parts


def crown():
    band = lathe("crown_band", [
        (0.00, 0.00), (0.72, 0.00), (0.76, 0.04), (0.76, 0.30),
        (0.72, 0.34), (0.00, 0.34),
    ], segments=72, close_top=False)
    smooth(band)
    M.assign(band, M.gold("gold_crown"))

    parts = [band]
    for i in range(6):
        a = TAU * i / 6
        pt = cone(f"pt{i}", r1=0.19, r2=0.0, depth=0.56,
                  loc=(0.70 * math.cos(a), 0.70 * math.sin(a), 0.60), verts=4,
                  rot=(0, 0, a))
        M.assign(pt, M.gold("gold_crown"))
        parts.append(pt)

        g = sphere(f"gem{i}", r=0.10, loc=(0.78 * math.cos(a), 0.78 * math.sin(a), 0.19), seg=20, rings=12)
        tints = [(0.85, 0.08, 0.22, 1), (0.10, 0.35, 0.95, 1), (0.10, 0.75, 0.35, 1)]
        M.assign(g, M.gem(f"gem_t{i%3}", tints[i % 3]))
        parts.append(g)
    return parts


def pearlnecklace():
    parts = []
    n = 34
    for i in range(n):
        t = i / (n - 1)
        a = math.pi * (0.12 + 0.76 * t)
        rx, ry = 0.95, 0.62
        x = rx * math.cos(a)
        y = -0.1
        z = 0.55 - ry * abs(math.sin(a)) * 0.0 + (0.95 - 0.95 * abs(math.cos(a))) * 0.0
        z = 0.95 - 0.78 * math.sin(a)
        p = sphere(f"pearl{i}", r=0.085, loc=(x, y, z), seg=18, rings=10)
        M.assign(p, M.plastic("pearl", (0.97, 0.95, 0.90, 1)))
        parts.append(p)
    clasp = sphere("clasp", r=0.10, loc=(0, -0.1, 0.17), seg=20, rings=12)
    M.assign(clasp, M.gem("sapphire", (0.10, 0.30, 0.92, 1)))
    parts.append(clasp)
    return parts


def container():
    box = cube("container", (2.4, 1.05, 1.05), loc=(0, 0, 0.53))
    bevel(box, 0.02, 2)
    M.assign(box, M.paint("cont_paint", (0.60, 0.13, 0.06, 1)))
    parts = [box]
    # corrugation
    for i in range(14):
        x = -1.08 + i * 0.166
        rib = cube(f"rib{i}", (0.045, 1.07, 1.0), loc=(x, 0, 0.53))
        M.assign(rib, M.paint("cont_rib", (0.68, 0.17, 0.08, 1)))
        parts.append(rib)
    for sgn in (1, -1):
        post = cube(f"post{sgn}", (0.10, 1.10, 1.08), loc=(sgn * 1.17, 0, 0.53))
        M.assign(post, M.dark_metal("cont_post"))
        parts.append(post)
    plate = cube("plate", (0.46, 0.02, 0.26), loc=(0, -0.54, 0.62))
    M.assign(plate, M.plastic("plate", (0.92, 0.92, 0.90, 1)))
    parts.append(plate)
    return parts


def suitcase():
    body = cube("case", (1.25, 0.46, 0.92), loc=(0, 0, 0.46))
    bevel(body, 0.07, 4)
    M.assign(body, M.leather("case_leather"))
    parts = [body]

    seam = cube("seam", (1.27, 0.48, 0.07), loc=(0, 0, 0.50))
    M.assign(seam, M.leather("case_seam", (0.20, 0.09, 0.04, 1)))
    parts.append(seam)

    for x in (-0.46, 0.46):
        s = cube(f"strap{x}", (0.14, 0.48, 0.94), loc=(x, 0, 0.46))
        M.assign(s, M.leather("case_strap", (0.18, 0.08, 0.03, 1)))
        parts.append(s)
        b = cube(f"buckle{x}", (0.17, 0.05, 0.17), loc=(x, -0.25, 0.60))
        M.assign(b, M.gold_worn())
        parts.append(b)

    handle = torus("handle", major=0.26, minor=0.045, loc=(0, 0, 0.95), rot=(math.radians(90), 0, 0))
    for v in handle.data.vertices:
        if v.co.z < 0:
            v.co.z *= 0.12
    M.assign(handle, M.leather("case_strap", (0.18, 0.08, 0.03, 1)))
    parts.append(handle)
    return parts


BUILDERS = {
    "coin": coin,
    "goldbar": goldbar,
    "diamondring": diamondring,
    "watch": watch,
    "vase": vase,
    "chest": chest,
    "crown": crown,
    "pearlnecklace": pearlnecklace,
    "container": container,
    "suitcase": suitcase,
}
