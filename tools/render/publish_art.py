"""Convert the Blender renders into web assets.

    python3 -I publish_art.py <renders-dir> <out-dir>

512 px renders are downscaled to 384 px: the largest the client ever shows one
is the 190 px stage hero, so 384 covers 2x displays with nothing wasted.
WebP keeps the alpha channel, so the soft contact shadow survives and the art
drops onto any card colour.
"""
import os
import sys

from PIL import Image

MAX = 384
QUALITY = 82


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)

    names = sorted(f for f in os.listdir(src) if f.endswith(".png"))
    total_png = total_webp = 0
    for n in names:
        im = Image.open(os.path.join(src, n)).convert("RGBA")

        # Trim to the art's own bounds, then pad back to square. Blender frames
        # by bounding box, but alpha still leaves uneven margins; this makes
        # every sprite optically the same size in a grid.
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        side = max(im.size)
        pad = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        pad.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        im = pad

        if side > MAX:
            im = im.resize((MAX, MAX), Image.LANCZOS)

        out = os.path.join(dst, n[:-4] + ".webp")
        im.save(out, "WEBP", quality=QUALITY, method=6)
        total_png += os.path.getsize(os.path.join(src, n))
        total_webp += os.path.getsize(out)
        print("  %-20s %6.1f KB" % (n[:-4], os.path.getsize(out) / 1024))

    print("\n%d assets  |  PNG %.1f MB -> WebP %.1f MB" %
          (len(names), total_png / 1e6, total_webp / 1e6))
    return 0


if __name__ == "__main__":
    sys.exit(main())
