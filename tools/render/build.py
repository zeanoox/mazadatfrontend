"""Render catalogue items.

    python3 -I build.py out/ coin watch crown     # named items
    python3 -I build.py out/ --all                # the whole catalogue
    python3 -I build.py out/ --list               # names only

Each item gets a fresh scene, so one bad model cannot contaminate the next.
"""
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

ALL = {}
ALL.update(objects.BUILDERS)
ALL.update(objects2.BUILDERS2)
ALL.update(objects3.BUILDERS3)
ALL.update(objects4.BUILDERS4)
ALL.update(objects5.BUILDERS5)

# vehicles want a lower, longer lens; characters a frontal one
HERO = {"sportscar", "racecar", "limousine", "suv", "convertible", "motorbike",
        "tyre", "bicycle"}


def camera_for(key):
    if key.startswith("bld_"):
        return "iso"
    if key.startswith("char_"):
        return "bust"
    if key in HERO:
        return "hero"
    return "product"


def render_one(key, outdir):
    builder = ALL[key]
    rig.setup(camera_for(key))
    parts = builder()
    rig.frame_object(parts)
    path = os.path.join(outdir, key + ".png")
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
