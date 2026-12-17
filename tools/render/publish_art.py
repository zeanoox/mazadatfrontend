"""Convert the Blender renders into web assets.

    python3 -I publish_art.py <renders-dir> <out-dir>

512 px renders are downscaled to 384 px: the largest the client ever shows one
is the 190 px stage hero, so 384 covers 2x displays with nothing wasted.
WebP keeps the alpha channel, so the soft contact shadow survives and the art
drops onto any card colour.
"""
import json
import os
import sys

from PIL import Image

MAX = 512
QUALITY = 82


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)

    names = sorted(f for f in os.listdir(src) if f.endswith(".png"))
    total_png = total_webp = 0
    # Slot anchors are exported in render pixels. The crop, pad and resize
    # below move them, so each one is carried through the same transform;
    # otherwise an item would be drawn where the model used to be.
    slots_out = {}
    slots_path = os.path.join(dst, "slots.json")
    if os.path.exists(slots_path):
        with open(slots_path) as fh:
            slots_out = json.load(fh)
    for n in names:
        im = Image.open(os.path.join(src, n)).convert("RGBA")
        key = n[:-4]
        sfile = os.path.join(src, key + ".slots.json")
        anchors = None
        if os.path.exists(sfile):
            with open(sfile) as fh:
                anchors = json.load(fh)

        # Trim to the art's own bounds, then pad back to square. Blender frames
        # by bounding box, but alpha still leaves uneven margins; this makes
        # every sprite optically the same size in a grid.
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        side = max(im.size)
        ox, oy = (side - im.width) // 2, (side - im.height) // 2
        pad = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        pad.paste(im, (ox, oy))
        im = pad

        scale = 1.0
        if side > MAX:
            im = im.resize((MAX, MAX), Image.LANCZOS)
            scale = MAX / side

        if anchors:
            cx, cy = (bbox[0], bbox[1]) if bbox else (0, 0)
            final = im.width
            slots_out[key] = [{
                "x": round(((a["x"] - cx + ox) * scale) / final, 4),
                "y": round(((a["y"] - cy + oy) * scale) / final, 4),
                "w": round((a["w"] * scale) / final, 4),
            } for a in anchors["slots"]]

        out = os.path.join(dst, n[:-4] + ".webp")
        im.save(out, "WEBP", quality=QUALITY, method=6)
        total_png += os.path.getsize(os.path.join(src, n))
        total_webp += os.path.getsize(out)
        print("  %-20s %6.1f KB" % (n[:-4], os.path.getsize(out) / 1024))

    if slots_out:
        with open(slots_path, "w") as fh:
            json.dump(slots_out, fh, indent=1, sort_keys=True)
        print("  slots.json: %d buildings" % len(slots_out))

    print("\n%d assets  |  PNG %.1f MB -> WebP %.1f MB" %
          (len(names), total_png / 1e6, total_webp / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
