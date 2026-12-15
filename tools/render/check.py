"""Build every model without rendering, to surface exceptions fast."""
import os, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, build

bad = []
for k in sorted(build.ALL):
    try:
        rig.setup(build.camera_for(k))
        parts = build.ALL[k]()
        rig.frame_object(parts)
        n = sum(1 for p in parts if p.type == "MESH")
        if n == 0:
            bad.append((k, "no mesh parts"))
    except Exception as e:
        bad.append((k, f"{type(e).__name__}: {e}"))
print("=" * 50)
if bad:
    for k, m in bad:
        print(f"FAIL {k:<20} {m}")
print(f"{len(build.ALL) - len(bad)}/{len(build.ALL)} build clean")
