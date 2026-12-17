"""Render catalogue items.

    python3 -I build.py out/ coin watch crown     # named items
    python3 -I build.py out/ --all                # the whole catalogue
    python3 -I build.py out/ --list               # names only

Each item gets a fresh scene, so one bad model cannot contaminate the next.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rig
import objects
import objects2
import objects3
import objects4
import objects5
import objects6

ALL = {}
ALL.update(objects.BUILDERS)
ALL.update(objects2.BUILDERS2)
ALL.update(objects3.BUILDERS3)
ALL.update(objects4.BUILDERS4)
ALL.update(objects5.BUILDERS5)
ALL.update(objects6.BUILDERS6)

# vehicles want a lower, longer lens; characters a frontal one
HERO = {"sportscar", "racecar", "limousine", "suv", "convertible", "motorbike",
        "tyre", "bicycle"}


def style_for(key):
    """The map and its people stay cartoon; the auction items go realistic."""
    if key.startswith(("bld_", "lmk_", "city_", "char_")):
        return "ink"
    return "real"


def camera_for(key):
    if key.startswith(("bld_", "lmk_")):
        return "iso"
    if key.startswith("char_"):
        return "bust"
    if key in HERO:
        return "hero"
    return "product"


def _edge_bevel(parts):
    """Put a tiny bevel on every hard edge.

    Nothing in the real world has a perfectly sharp edge, and a sharp edge
    catches no highlight at all. A sub-millimetre bevel gives every corner a
    thin specular line, which does more for realism than extra samples.
    """
    for ob in parts:
        if ob.type != "MESH":
            continue
        if any(m.type == "BEVEL" and m.name == "edge" for m in ob.modifiers):
            continue
        b = ob.modifiers.new("edge", "BEVEL")
        b.width = 0.006
        b.segments = 2
        b.limit_method = "ANGLE"
        b.angle_limit = math.radians(35)
        b.harden_normals = False


def _project_slots(slots):
    """Where each slot lands in the rendered image.

    Must run after frame_object, which is what finally places the camera.
    Returns pixel coordinates from the top-left, and the on-screen width of a
    slot, so the app can size the sprite it drops in.
    """
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    scene = bpy.context.scene
    # frame_object aims the camera with a TRACK_TO constraint, and a
    # constraint does not touch matrix_world until the scene is evaluated.
    # Projecting before that uses the camera's unrotated matrix, which drops
    # every anchor onto the roof instead of the floor.
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(dg)
    res = rig.RES
    # An orthographic frame maps world units to pixels by a constant factor.
    per_unit = res / cam.data.ortho_scale if cam.data.type == "ORTHO" else None
    out = []
    for (x, y, z, scale) in slots:
        v = world_to_camera_view(scene, cam, Vector((x, y, z)))
        out.append({
            "x": round(v.x * res, 2),
            "y": round((1.0 - v.y) * res, 2),      # image coords, top-left origin
            "w": round(scale * per_unit, 2) if per_unit else round(scale * res * 0.25, 2),
        })
    return out


def render_one(key, outdir):
    builder = ALL[key]
    rig.setup(camera_for(key), style_for(key))
    built = builder()
    slots = []
    if isinstance(built, tuple):
        parts, slots = built
    else:
        parts = built
    if style_for(key) == "real":
        _edge_bevel(parts)
    rig.frame_object(parts)
    path = os.path.join(outdir, key + ".png")
    if slots:
        import json
        with open(os.path.join(outdir, key + ".slots.json"), "w") as fh:
            json.dump({"res": rig.RES, "slots": _project_slots(slots)}, fh)
    t0 = time.time()
    rig.render(path)
    return path, time.time() - t0


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    outdir = sys.argv[1]
    if sys.argv[2] == "--list":
        print(" ".join(sorted(ALL)))
        print(len(ALL), "builders")
        return 0
    os.makedirs(outdir, exist_ok=True)
    keys = sorted(ALL) if sys.argv[2] == "--all" else sys.argv[2:]

    ok = fail = 0
    for k in keys:
        if k not in ALL:
            print("  ?  unknown item: " + k, flush=True)
            continue
        try:
            path, secs = render_one(k, outdir)
            ok += 1
            print("  ok {:<18}{:5.1f}s".format(k, secs), flush=True)
        except Exception as e:
            fail += 1
            print("  !! {:<18}{}: {}".format(k, type(e).__name__, e), flush=True)
    print("done: {} ok, {} failed".format(ok, fail), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
