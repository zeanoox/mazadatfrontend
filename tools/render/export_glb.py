"""Export catalogue items as GLB for the in-browser rotate viewer.

    python3 -I export_glb.py <out-dir> [name ...]
    python3 -I export_glb.py <out-dir> --items     # every rotatable item

Only *items* are exported. Characters and city pins are never rotated in the
UI, so shipping their geometry would be dead weight.

Models are decimated before export: the renders need smooth silhouettes, but
a 200 KB download spinning in a 320 px box does not, and these are fetched
one at a time over mobile data.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import rig
import build

SKIP_PREFIX = ("char_", "city_")
DECIMATE = 0.45          # keep 45% of faces; silhouettes stay clean at icon size


def rotatable():
    return [k for k in sorted(build.ALL) if not k.startswith(SKIP_PREFIX)]


def export_one(key, outdir):
    rig.setup("product")
    parts = build.ALL[key]()

    meshes = [o for o in parts if o.type == "MESH"]
    for o in meshes:
        if len(o.data.polygons) > 400:
            m = o.modifiers.new("dec", "DECIMATE")
            m.ratio = DECIMATE

    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]

    path = os.path.join(outdir, key + ".glb")
    kw = dict(filepath=path, export_format="GLB", use_selection=True,
              export_apply=True, export_yup=True)
    try:
        bpy.ops.export_scene.gltf(**kw, export_draco_mesh_compression_enable=True,
                                  export_draco_mesh_compression_level=6)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    return path, os.path.getsize(path)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    outdir = sys.argv[1]
    os.makedirs(outdir, exist_ok=True)
    keys = rotatable() if sys.argv[2] == "--items" else sys.argv[2:]

    total = 0
    for k in keys:
        if k not in build.ALL:
            print("  ?  unknown: " + k)
            continue
        try:
            path, size = export_one(k, outdir)
            total += size
            print("  ok {:<18}{:7.1f} KB".format(k, size / 1024), flush=True)
        except Exception as e:
            print("  !! {:<18}{}: {}".format(k, type(e).__name__, e), flush=True)
    print("\n{} models, {:.1f} MB total".format(len(keys), total / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
