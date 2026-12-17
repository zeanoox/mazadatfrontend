"""City buildings for the My City map.

Rendered with the orthographic "iso" camera so they line up on the isometric
grid in the app. There is no plinth: the land tile the app draws underneath is
the ground, so each building stands on z=0 and fills about one 2x2 block.

Every venue is built OPEN — a canopy on pillars, a courtyard, a glazed front —
so the slots inside stay visible from the isometric angle. Each builder returns
``(parts, slots)``; a slot is ``(x, y, z, scale)`` in world space, marking where
the app draws the sprite of whatever the player put there. An empty slot has to
read as empty on its own, so each is a painted bay, a pedestal or an empty
frame rather than a blank patch of floor.
"""
import math

import materials as M
from objects import cube, cyl, sphere, cone, torus, smooth, bevel

# Desert town palette: sand walls, baked-clay and teal roofs, white trim.
SAND_D = (0.66, 0.47, 0.25, 1)
PLASTER = (0.90, 0.82, 0.66, 1)
CLAY = (0.64, 0.28, 0.16, 1)
TEAL = (0.08, 0.46, 0.52, 1)
BLUE = (0.13, 0.30, 0.58, 1)
GLASS = (0.16, 0.56, 0.70, 1)
STONE = (0.56, 0.50, 0.42, 1)
FLOOR = (0.46, 0.44, 0.42, 1)

PAD = 0.10          # thickness of the ground pad
EPS = 0.14          # how far above a pad an item's sprite is anchored

# The iso camera looks along (-1, +1, -1), so the sight line from a floor slot
# rises one unit for every unit it travels towards the viewer. A canopy at the
# usual height crosses that line and hides the slots underneath, which is why
# these buildings are tall and their roofs do not overhang the open front.
LIFT = 0.26         # extra clearance under every canopy


def _move(parts, dx=0.0, dy=0.0, dz=0.0):
    for p in parts:
        x, y, z = p.location
        p.location = (x + dx, y + dy, z + dz)
    return parts


def _ground(name, tint=(0.80, 0.66, 0.42, 1), r=1.0):
    """Sandy parcel with a stone kerb, to sit on the desert tile."""
    out = []
    g = cube(name, (r * 2, r * 2, PAD), loc=(0, 0, PAD / 2))
    bevel(g, width=0.03, segments=2)
    M.assign(g, M.ceramic(name + "_m", tint))
    out.append(g)
    for i in range(4):
        a = i * math.pi / 2
        k = cube("%s_k%d" % (name, i), (r * 2, 0.07, 0.07), loc=(0, 0, PAD))
        k.rotation_euler = (0, 0, a)
        k.location = (math.sin(a) * (r - 0.03), -math.cos(a) * (r - 0.03), PAD)
        M.assign(k, M.ceramic(name + "_km", STONE))
        out.append(k)
    return out


def _slab(name, sx, sy, z, tint=FLOOR):
    s = cube(name, (sx, sy, 0.07), loc=(0, 0, z + 0.035))
    bevel(s, width=0.015, segments=2)
    M.assign(s, M.ceramic(name + "_m", tint))
    return s


def _pillar(name, x, y, z, h, r=0.055, tint=PLASTER):
    p = cyl(name, r=r, depth=h, loc=(x, y, z + h / 2), verts=12)
    M.assign(p, M.ceramic(name + "_m", tint))
    return p


def _canopy(name, sx, sy, z, tint=CLAY, th=0.10):
    """Flat roof slab with a lip, so an open building still reads as one."""
    out = []
    r = cube(name, (sx, sy, th), loc=(0, 0, z + th / 2))
    bevel(r, width=0.02, segments=2)
    M.assign(r, M.plastic(name + "_m", tint))
    out.append(r)
    edges = [(0, sy / 2 - 0.03, sx, 0.06), (0, -sy / 2 + 0.03, sx, 0.06),
             (sx / 2 - 0.03, 0, 0.06, sy), (-sx / 2 + 0.03, 0, 0.06, sy)]
    for i, (ox, oy, w, d) in enumerate(edges):
        p = cube("%s_l%d" % (name, i), (w, d, 0.09), loc=(ox, oy, z + th))
        M.assign(p, M.plastic(name + "_lm", tint))
        out.append(p)
    return out


def _wall(name, sx, sy, cz, h, tint=PLASTER):
    w = cube(name, (sx, sy, h), loc=(0, 0, cz))
    bevel(w, width=0.02, segments=2)
    M.assign(w, M.ceramic(name + "_m", tint))
    return w


def _sign(name, tint, loc, w=0.9, h=0.20):
    out = []
    s = cube(name, (w, 0.07, h), loc=loc)
    bevel(s, width=0.02, segments=2)
    M.assign(s, M.paint(name + "_m", tint))
    out.append(s)
    b = cube(name + "_b", (w * 0.80, 0.04, h * 0.40), loc=(loc[0], loc[1] - 0.035, loc[2]))
    M.assign(b, M.ceramic(name + "_bm", (0.95, 0.92, 0.85, 1)))
    out.append(b)
    return out


def _bay_lines(prefix, xs, y, z, depth):
    out = []
    for i, x in enumerate(xs):
        ln = cube("%s%d" % (prefix, i), (0.022, depth, 0.012), loc=(x, y, z + 0.078))
        M.assign(ln, M.paint(prefix + "m", (0.95, 0.92, 0.80, 1)))
        out.append(ln)
    return out


def _pedestal(name, x, y, z, r=0.13, h=0.16, tint=PLASTER):
    out = []
    p = cyl(name, r=r, depth=h, loc=(x, y, z + h / 2), verts=16)
    bevel(p, width=0.015, segments=2)
    M.assign(p, M.ceramic(name + "_m", tint))
    out.append(p)
    cap = cyl(name + "_c", r=r * 1.12, depth=0.03, loc=(x, y, z + h), verts=16)
    M.assign(cap, M.ceramic(name + "_cm", STONE))
    out.append(cap)
    return out


def _frame(name, x, y, z, w=0.26, h=0.30):
    """Empty picture frame on a wall, facing -Y."""
    out = []
    bars = [(0, h / 2, w, 0.035), (0, -h / 2, w, 0.035),
            (-w / 2, 0, 0.035, h), (w / 2, 0, 0.035, h)]
    for i, (ox, oz, sx, sz) in enumerate(bars):
        b = cube("%s_%d" % (name, i), (sx, 0.045, sz), loc=(x + ox, y, z + oz))
        M.assign(b, M.wood(name + "_m"))
        out.append(b)
    back = cube(name + "_bk", (w - 0.04, 0.02, h - 0.04), loc=(x, y + 0.02, z))
    M.assign(back, M.ceramic(name + "_bkm", (0.80, 0.76, 0.70, 1)))
    out.append(back)
    return out


def _niche(name, x, y, z, w=0.20, h=0.26):
    """Recessed shelf box with a gold lip, open towards -Y."""
    out = []
    b = cube(name, (w, 0.16, h), loc=(x, y, z))
    M.assign(b, M.ceramic(name + "_m", (0.12, 0.16, 0.28, 1)))
    out.append(b)
    lip = cube(name + "_l", (w + 0.04, 0.05, 0.03), loc=(x, y - 0.08, z - h / 2))
    M.assign(lip, M.gold(name + "_lm"))
    out.append(lip)
    return out


# ---------------------------------------------------------------- venues


def bld_land():
    """Walled yard with four stone display pads. cap 4."""
    parts = _ground("ld_g")
    parts.append(_slab("ld_f", 1.72, 1.72, PAD, tint=(0.74, 0.60, 0.38, 1)))
    z = PAD + 0.07
    slots = []
    for i, (x, y) in enumerate([(-0.42, -0.42), (0.42, -0.42), (-0.42, 0.42), (0.42, 0.42)]):
        pd = cube("ld_p%d" % i, (0.50, 0.50, 0.06), loc=(x, y, z + 0.03))
        bevel(pd, width=0.015, segments=2)
        M.assign(pd, M.ceramic("ld_pm", STONE))
        parts.append(pd)
        slots.append((x, y, z + 0.06 + EPS, 0.46))
    for i, (x, y, sx, sy) in enumerate([(0, 0.88, 1.84, 0.09),
                                        (-0.88, 0, 0.09, 1.84), (0.88, 0, 0.09, 1.84)]):
        w = cube("ld_w%d" % i, (sx, sy, 0.30), loc=(x, y, PAD + 0.15))
        bevel(w, width=0.02, segments=2)
        M.assign(w, M.ceramic("ld_wm", PLASTER))
        parts.append(w)
    for i, x in enumerate((-0.86, 0.86)):
        post = cube("ld_gp%d" % i, (0.14, 0.14, 0.52), loc=(x, -0.88, PAD + 0.26))
        bevel(post, width=0.02, segments=2)
        M.assign(post, M.ceramic("ld_gpm", SAND_D))
        parts.append(post)
    return parts, slots


def bld_jewelry():
    """Glazed shopfront with six lit pedestals behind the glass. cap 6."""
    parts = _ground("jw_g")
    parts.append(_slab("jw_f", 1.80, 1.46, PAD, tint=(0.36, 0.30, 0.26, 1)))
    z = PAD + 0.07
    slots = []
    for i in range(6):
        x = -0.58 + (i % 3) * 0.58
        y = -0.26 + (0 if i < 3 else 1) * 0.52
        parts += _pedestal("jw_p%d" % i, x, y, z)
        slots.append((x, y, z + 0.19 + EPS, 0.30))
    hw = 0.92 + LIFT
    parts.append(_wall("jw_bw", 1.80, 0.12, z + hw / 2, hw))
    parts[-1].location = (0, 0.70, z + hw / 2)
    parts.append(_wall("jw_sw", 0.12, 1.46, z + hw / 2, hw))
    parts[-1].location = (-0.86, 0, z + hw / 2)
    # a low glass counter along the open front, not a full window
    glass = cube("jw_gl", (1.60, 0.04, 0.17), loc=(0, -0.70, z + 0.12))
    M.assign(glass, M.paint("jw_glm", GLASS))
    parts.append(glass)
    parts += _move(_canopy("jw_roof", 1.94, 1.42, z + 0.92 + LIFT, tint=TEAL), dy=0.14)
    parts += _sign("jw_sign", (0.84, 0.54, 0.08, 1), (0, -0.72, z + 1.08 + LIFT), w=1.10)
    ring = torus("jw_ring", major=0.19, minor=0.042, loc=(0, 0.14, z + 1.30 + LIFT),
                 rot=(math.radians(90), 0, 0))
    smooth(ring)
    M.assign(ring, M.gold("jw_gold"))
    parts.append(ring)
    return parts, slots


def bld_showroom():
    """Open car park under a canopy: five marked bays. cap 5."""
    parts = _ground("sh_g")
    parts.append(_slab("sh_f", 1.90, 1.40, PAD, tint=FLOOR))
    z = PAD + 0.07
    slots = []
    for i, x in enumerate((-0.72, -0.36, 0.0, 0.36, 0.72)):
        patch = cube("sh_b%d" % i, (0.32, 1.12, 0.014), loc=(x, 0.02, z + 0.077))
        M.assign(patch, M.ceramic("sh_bm", (0.55, 0.53, 0.51, 1)))
        parts.append(patch)
        slots.append((x, 0.02, z + 0.09 + EPS, 0.33))
    parts += _bay_lines("sh_l", [-0.90, -0.54, -0.18, 0.18, 0.54, 0.90], 0.02, z, 1.16)
    parts.append(_wall("sh_bw", 1.96, 0.12, z + 0.48, 0.96))
    parts[-1].location = (0, 0.68, z + 0.48)
    off = cube("sh_off", (0.42, 0.40, 0.62), loc=(-0.76, 0.46, z + 0.31))
    bevel(off, width=0.025, segments=2)
    M.assign(off, M.paint("sh_offm", GLASS))
    parts.append(off)
    # corner posts hold the canopy up without closing the two open sides
    for i, (x, y) in enumerate([(-0.92, -0.62), (0.92, -0.62), (-0.92, 0.62), (0.92, 0.62)]):
        parts.append(_pillar("sh_c%d" % i, x, y, z, 0.90 + LIFT, r=0.055))
    parts += _move(_canopy("sh_roof", 2.04, 1.34, z + 0.90 + LIFT, tint=BLUE), dy=0.14)
    parts += _sign("sh_sign", BLUE, (0, -0.74, z + 1.06 + LIFT), w=1.16)
    return parts, slots


def bld_gallery():
    """Courtyard gallery: three framed walls and three easels. cap 6."""
    parts = _ground("gl_g")
    parts.append(_slab("gl_f", 1.78, 1.52, PAD, tint=(0.78, 0.74, 0.68, 1)))
    z = PAD + 0.07
    slots = []
    parts.append(_wall("gl_bw", 1.86, 0.12, z + 0.50, 1.00, tint=(0.94, 0.92, 0.88, 1)))
    parts[-1].location = (0, 0.74, z + 0.50)
    parts.append(_wall("gl_sw", 0.12, 1.52, z + 0.50, 1.00, tint=(0.94, 0.92, 0.88, 1)))
    parts[-1].location = (-0.86, 0, z + 0.50)
    for i, x in enumerate((-0.58, 0.0, 0.58)):
        parts += _frame("gl_fr%d" % i, x, 0.66, z + 0.58)
        slots.append((x, 0.62, z + 0.58, 0.26))
    for i, (x, y) in enumerate([(-0.52, -0.14), (0.0, -0.38), (0.52, -0.14)]):
        for j, (ox, oy) in enumerate([(-0.10, 0.06), (0.10, 0.06), (0.0, -0.10)]):
            leg = cyl("gl_e%d%d" % (i, j), r=0.022, depth=0.42, loc=(x + ox, y + oy, z + 0.21), verts=8)
            leg.rotation_euler = (math.radians(oy * 55), math.radians(-ox * 55), 0)
            M.assign(leg, M.wood("gl_wood"))
            parts.append(leg)
        tray = cube("gl_t%d" % i, (0.30, 0.06, 0.035), loc=(x, y, z + 0.42))
        M.assign(tray, M.wood("gl_wood"))
        parts.append(tray)
        slots.append((x, y - 0.03, z + 0.58, 0.26))
    parts += _move(_canopy("gl_roof", 1.92, 0.52, z + 1.00, tint=(0.34, 0.32, 0.36, 1)), dy=0.72)
    return parts, slots


def bld_museum():
    """Colonnade with six plinths under a dome. cap 6."""
    parts = _ground("ms_g")
    parts.append(_slab("ms_f", 1.84, 1.56, PAD, tint=(0.84, 0.76, 0.60, 1)))
    z = PAD + 0.07
    slots = []
    for i in range(6):
        x = -0.56 + (i % 3) * 0.56
        y = -0.28 + (0 if i < 3 else 1) * 0.56
        parts += _pedestal("ms_p%d" % i, x, y, z, r=0.14, h=0.22, tint=(0.90, 0.84, 0.70, 1))
        slots.append((x, y, z + 0.25 + EPS, 0.30))
    parts.append(_wall("ms_bw", 1.90, 0.14, z + 0.59, 1.18, tint=(0.90, 0.82, 0.64, 1)))
    parts[-1].location = (0, 0.76, z + 0.59)
    for i, x in enumerate((-0.88, -0.30, 0.30, 0.88)):
        parts.append(_pillar("ms_c%d" % i, x, -0.70, z, 0.92 + LIFT, r=0.075, tint=(0.95, 0.91, 0.82, 1)))
    arch = cube("ms_arch", (1.94, 0.22, 0.16), loc=(0, -0.70, z + 1.00 + LIFT))
    M.assign(arch, M.ceramic("ms_am", (0.88, 0.80, 0.62, 1)))
    parts.append(arch)
    parts += _canopy("ms_roof", 1.98, 1.62, z + 0.92 + LIFT, tint=(0.80, 0.72, 0.56, 1), th=0.09)
    ped = cyl("ms_dp", r=0.38, depth=0.10, loc=(0, 0.10, z + 1.06 + LIFT), verts=24)
    M.assign(ped, M.ceramic("ms_dpm", (0.84, 0.76, 0.58, 1)))
    parts.append(ped)
    dome = sphere("ms_dome", r=0.34, loc=(0, 0.10, z + 1.10 + LIFT))
    dome.scale = (1, 1, 0.80)
    smooth(dome)
    M.assign(dome, M.paint("ms_dm", TEAL))
    parts.append(dome)
    fin = cone("ms_fin", r1=0.045, r2=0.0, depth=0.18, loc=(0, 0.10, z + 1.42 + LIFT), verts=12)
    M.assign(fin, M.gold("ms_gold"))
    parts.append(fin)
    return parts, slots


def bld_watchvault():
    """Tower with a wall of seven open niches and a clock. cap 7."""
    parts = _ground("wv_g")
    parts.append(_slab("wv_f", 1.60, 1.30, PAD, tint=(0.26, 0.28, 0.36, 1)))
    z = PAD + 0.07
    slots = []
    parts.append(_wall("wv_bw", 1.64, 0.20, z + 0.73, 1.46, tint=(0.22, 0.27, 0.42, 1)))
    parts[-1].location = (0, 0.56, z + 0.73)
    parts.append(_wall("wv_sw", 0.14, 1.30, z + 0.73, 1.46, tint=(0.20, 0.25, 0.39, 1)))
    parts[-1].location = (-0.68, 0, z + 0.73)
    for i in range(7):
        row = 0 if i < 4 else 1
        n = 4 if row == 0 else 3
        k = i if row == 0 else i - 4
        x = -0.45 + k * (0.90 / (n - 1))
        zz = z + (0.34 if row == 0 else 0.86)
        parts += _niche("wv_n%d" % i, x, 0.50, zz)
        slots.append((x, 0.42, zz, 0.22))
    parts += _canopy("wv_roof", 1.72, 1.40, z + 1.46, tint=(0.12, 0.16, 0.28, 1))
    face = cyl("wv_face", r=0.25, depth=0.06, loc=(0, -0.60, z + 1.14),
               rot=(math.radians(90), 0, 0), verts=32)
    smooth(face)
    M.assign(face, M.ceramic("wv_fm", (0.95, 0.92, 0.85, 1)))
    parts.append(face)
    rim = torus("wv_rim", major=0.25, minor=0.03, loc=(0, -0.60, z + 1.14),
                rot=(math.radians(90), 0, 0))
    smooth(rim)
    M.assign(rim, M.gold("wv_gold"))
    parts.append(rim)
    for n, (ln, ang) in enumerate(((0.17, 1.1), (0.12, 2.5))):
        h = cube("wv_h%d" % n, (0.03, 0.04, ln), loc=(0, -0.64, z + 1.14))
        h.location = (math.sin(ang) * ln / 2, -0.64, z + 1.14 + math.cos(ang) * ln / 2)
        h.rotation_euler = (0, -ang, 0)
        M.assign(h, M.dark_metal("wv_hand"))
        parts.append(h)
    return parts, slots


def bld_treasury():
    """Open strongroom: five shelves behind a swung-open vault door. cap 5."""
    parts = _ground("tr_g")
    parts.append(_slab("tr_f", 1.74, 1.40, PAD, tint=(0.38, 0.35, 0.31, 1)))
    z = PAD + 0.07
    slots = []
    parts.append(_wall("tr_bw", 1.78, 0.18, z + 0.53, 1.06, tint=(0.46, 0.42, 0.37, 1)))
    parts[-1].location = (0, 0.62, z + 0.53)
    parts.append(_wall("tr_sw", 0.16, 1.40, z + 0.53, 1.06, tint=(0.42, 0.38, 0.34, 1)))
    parts[-1].location = (-0.78, 0, z + 0.53)
    for row, (n, zz) in enumerate([(3, z + 0.30), (2, z + 0.74)]):
        shelf = cube("tr_s%d" % row, (1.44, 0.34, 0.05), loc=(0, 0.44, zz - 0.07))
        bevel(shelf, width=0.012, segments=2)
        M.assign(shelf, M.wood("tr_wood"))
        parts.append(shelf)
        for k in range(n):
            x = -0.46 + k * (0.92 / (n - 1))
            slots.append((x, 0.40, zz + 0.09, 0.26))
    door = cyl("tr_door", r=0.33, depth=0.09, loc=(-0.60, -0.56, z + 0.40),
               rot=(math.radians(90), 0, math.radians(58)), verts=32)
    smooth(door)
    M.assign(door, M.gold_worn("tr_gold"))
    parts.append(door)
    hub = cyl("tr_hub", r=0.09, depth=0.11, loc=(-0.62, -0.60, z + 0.40),
              rot=(math.radians(90), 0, math.radians(58)), verts=20)
    smooth(hub)
    M.assign(hub, M.steel("tr_steel"))
    parts.append(hub)
    parts += _canopy("tr_roof", 1.86, 1.50, z + 1.06, tint=(0.30, 0.27, 0.24, 1))
    for i, x in enumerate((-0.58, 0.58)):
        c = cube("tr_c%d" % i, (0.20, 0.20, 0.26), loc=(x, 0.20, z + 1.24))
        bevel(c, width=0.02, segments=2)
        M.assign(c, M.gold("tr_gold2"))
        parts.append(c)
    return parts, slots


def bld_realty():
    """Sales lot: five marked pads with price posts, and a billboard. cap 5."""
    parts = _ground("rl_g")
    parts.append(_slab("rl_f", 1.84, 1.56, PAD, tint=(0.72, 0.62, 0.44, 1)))
    z = PAD + 0.07
    slots = []
    for i, (x, y) in enumerate([(-0.58, -0.32), (0.0, -0.32), (0.58, -0.32),
                                (-0.30, 0.30), (0.30, 0.30)]):
        pd = cube("rl_p%d" % i, (0.46, 0.44, 0.05), loc=(x, y, z + 0.025))
        bevel(pd, width=0.012, segments=2)
        M.assign(pd, M.ceramic("rl_pm", (0.84, 0.80, 0.72, 1)))
        parts.append(pd)
        post = cube("rl_sp%d" % i, (0.03, 0.03, 0.20), loc=(x - 0.20, y - 0.17, z + 0.14))
        M.assign(post, M.wood("rl_wood"))
        parts.append(post)
        tag = cube("rl_tg%d" % i, (0.14, 0.02, 0.09), loc=(x - 0.20, y - 0.18, z + 0.26))
        M.assign(tag, M.paint("rl_tgm", (0.10, 0.40, 0.24, 1)))
        parts.append(tag)
        slots.append((x, y, z + 0.05 + EPS, 0.40))
    office = cube("rl_o", (0.68, 0.54, 0.76), loc=(0.58, 0.74, z + 0.38))
    bevel(office, width=0.025, segments=2)
    M.assign(office, M.ceramic("rl_om", PLASTER))
    parts.append(office)
    win = cube("rl_w", (0.48, 0.05, 0.24), loc=(0.58, 0.46, z + 0.46))
    M.assign(win, M.paint("rl_wm", GLASS))
    parts.append(win)
    parts += _move(_canopy("rl_roof", 0.78, 0.64, z + 0.76, tint=CLAY, th=0.08),
                   dx=0.58, dy=0.74)
    for i, x in enumerate((-0.84, -0.44)):
        parts.append(_pillar("rl_bp%d" % i, x, 0.80, z, 0.62, r=0.035, tint=SAND_D))
    board = cube("rl_bd", (0.62, 0.05, 0.34), loc=(-0.64, 0.80, z + 0.78))
    bevel(board, width=0.02, segments=2)
    M.assign(board, M.paint("rl_bdm", (0.10, 0.40, 0.24, 1)))
    parts.append(board)
    return parts, slots


BUILDERS5 = {
    "bld_land": bld_land,
    "bld_jewelry": bld_jewelry,
    "bld_showroom": bld_showroom,
    "bld_gallery": bld_gallery,
    "bld_museum": bld_museum,
    "bld_watchvault": bld_watchvault,
    "bld_treasury": bld_treasury,
    "bld_realty": bld_realty,
}
