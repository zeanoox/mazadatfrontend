"""Build every model without rendering, to surface exceptions fast."""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, build

bad = []
for k in sorted(build.ALL):
    try:
        rig.setup(build.camera_for(k))
        built = build.ALL[k]()
        parts, slots = built if isinstance(built, tuple) else (built, [])
        rig.frame_object(parts)
        n = sum(1 for p in parts if p.type == "MESH")
        if n == 0:
            bad.append((k, "no mesh parts"))
        if k.startswith("bld_") and not slots:
            bad.append((k, "building exports no slots"))
    except Exception as e:
        bad.append((k, f"{type(e).__name__}: {e}"))
print("=" * 50)
if bad:
    for k, m in bad:
        print(f"FAIL {k:<20} {m}")
print(f"{len(build.ALL) - len(bad)}/{len(build.ALL)} build clean")
