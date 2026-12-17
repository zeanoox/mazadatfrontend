"""Landmarks for the My City map.

These hold no items. Buying one adds its own worth to the city and lifts the
value of everything already on display, so a player who runs out of useful
shops still has something to spend on. Same iso camera and cartoon ink style
as the venues, and the same 2x2 footprint.
"""
import math

import materials as M
from objects import cube, cyl, sphere, cone, torus, smooth, bevel
from objects5 import _ground, _slab, _pillar, _canopy, _move, PAD, PLASTER, CLAY, TEAL, STONE, SAND_D

WATER = (0.12, 0.52, 0.72, 1)
LEAF = (0.18, 0.46, 0.20, 1)
TRUNK = (0.42, 0.29, 0.15, 1)


def _palm(name, x, y, z, h=0.72, lean=0.05):
    out = []
    t = cyl(name, r=0.045, depth=h, loc=(x, y, z + h / 2), verts=10)
    t.rotation_euler = (0, lean, 0)
    M.assign(t, M.wood(name + "_t", TRUNK))
    out.append(t)
    for i in range(6):
        a = i * math.pi / 3
        f = cube("%s_f%d" % (name, i), (0.30, 0.09, 0.028),
                 loc=(x + math.cos(a) * 0.15, y + math.sin(a) * 0.15, z + h + 0.02))
        f.rotation_euler = (0, math.radians(-16), a)
        M.assign(f, M.plastic(name + "_fm", LEAF))
        out.append(f)
    c = sphere(name + "_c", r=0.055, loc=(x, y, z + h))
    smooth(c)
    M.assign(c, M.wood(name + "_t", TRUNK))
    out.append(c)
    return out


def lmk_fountain():
    """Tiered fountain on a paved square."""
    parts = _ground("fn_g", tint=(0.84, 0.74, 0.54, 1))
    parts.append(_slab("fn_f", 1.80, 1.80, PAD, tint=(0.88, 0.84, 0.76, 1)))
    z = PAD + 0.07
    basin = cyl("fn_b", r=0.68, depth=0.22, loc=(0, 0, z + 0.11), verts=32)
    smooth(basin, 50)
    M.assign(basin, M.ceramic("fn_bm", (0.90, 0.86, 0.78, 1)))
    parts.append(basin)
    water = cyl("fn_w", r=0.60, depth=0.04, loc=(0, 0, z + 0.21), verts=32)
    smooth(water, 50)
    M.assign(water, M.paint("fn_wm", WATER))
    parts.append(water)
    for i, (r, h) in enumerate([(0.30, 0.26), (0.18, 0.20)]):
        zz = z + 0.22 + i * 0.26
        col = cyl("fn_c%d" % i, r=r * 0.32, depth=h, loc=(0, 0, zz + h / 2), verts=16)
        M.assign(col, M.ceramic("fn_cm", (0.92, 0.88, 0.80, 1)))
        parts.append(col)
        bowl = cyl("fn_d%d" % i, r=r, depth=0.07, loc=(0, 0, zz + h), verts=24)
        bevel(bowl, width=0.02, segments=2)
        M.assign(bowl, M.ceramic("fn_dm", (0.94, 0.90, 0.82, 1)))
        parts.append(bowl)
    top = sphere("fn_top", r=0.09, loc=(0, 0, z + 0.80))
    smooth(top)
    M.assign(top, M.gold("fn_gold"))
    parts.append(top)
    for i, (x, y) in enumerate([(-0.74, -0.74), (0.74, -0.74), (-0.74, 0.74), (0.74, 0.74)]):
        parts += _palm("fn_p%d" % i, x, y, z, h=0.56)
    return parts


def lmk_park():
    """Walled garden: lawn, palms, a path and a bench."""
    parts = _ground("pk_g", tint=(0.78, 0.66, 0.44, 1))
    parts.append(_slab("pk_f", 1.76, 1.76, PAD, tint=(0.30, 0.56, 0.24, 1)))
    z = PAD + 0.07
    path = cube("pk_path", (1.76, 0.30, 0.02), loc=(0, -0.12, z + 0.01))
    M.assign(path, M.ceramic("pk_pm", (0.86, 0.80, 0.68, 1)))
    parts.append(path)
    for i, (x, y) in enumerate([(-0.52, 0.46), (0.10, 0.52), (0.62, 0.34), (-0.62, -0.56), (0.48, -0.60)]):
        parts += _palm("pk_t%d" % i, x, y, z, h=0.60 + (i % 3) * 0.08)
    seat = cube("pk_s", (0.44, 0.13, 0.04), loc=(-0.12, -0.44, z + 0.17))
    M.assign(seat, M.wood("pk_wood"))
    parts.append(seat)
    back = cube("pk_sb", (0.44, 0.04, 0.14), loc=(-0.12, -0.38, z + 0.25))
    M.assign(back, M.wood("pk_wood"))
    parts.append(back)
    for i, x in enumerate((-0.30, 0.06)):
        lg = cube("pk_lg%d" % i, (0.04, 0.12, 0.16), loc=(x, -0.44, z + 0.08))
        M.assign(lg, M.dark_metal("pk_dm"))
        parts.append(lg)
    for i in range(4):
        a = i * math.pi / 2
        w = cube("pk_w%d" % i, (1.80, 0.07, 0.16), loc=(0, 0, z + 0.08))
        w.rotation_euler = (0, 0, a)
        w.location = (math.sin(a) * 0.86, -math.cos(a) * 0.86, z + 0.08)
        M.assign(w, M.ceramic("pk_wm", PLASTER))
        parts.append(w)
    return parts


def lmk_mosque():
    """Domed prayer hall with a minaret."""
    parts = _ground("mq_g", tint=(0.84, 0.74, 0.54, 1))
    parts.append(_slab("mq_f", 1.76, 1.60, PAD, tint=(0.90, 0.86, 0.76, 1)))
    z = PAD + 0.07
    hall = cube("mq_h", (1.34, 1.18, 0.62), loc=(-0.10, 0.10, z + 0.31))
    bevel(hall, width=0.03, segments=2)
    M.assign(hall, M.ceramic("mq_hm", (0.94, 0.90, 0.80, 1)))
    parts.append(hall)
    for i, x in enumerate((-0.56, -0.10, 0.36)):
        arch = cube("mq_a%d" % i, (0.22, 0.06, 0.34), loc=(x, -0.50, z + 0.22))
        M.assign(arch, M.paint("mq_am", TEAL))
        parts.append(arch)
        cap = cyl("mq_ac%d" % i, r=0.11, depth=0.06, loc=(x, -0.50, z + 0.39),
                  rot=(math.radians(90), 0, 0), verts=16)
        smooth(cap)
        M.assign(cap, M.paint("mq_am", TEAL))
        parts.append(cap)
    drum = cyl("mq_dr", r=0.40, depth=0.10, loc=(-0.10, 0.10, z + 0.67), verts=28)
    M.assign(drum, M.ceramic("mq_dm", (0.90, 0.86, 0.76, 1)))
    parts.append(drum)
    dome = sphere("mq_d", r=0.40, loc=(-0.10, 0.10, z + 0.72))
    dome.scale = (1, 1, 0.92)
    smooth(dome)
    M.assign(dome, M.paint("mq_dmm", TEAL))
    parts.append(dome)
    fin = cone("mq_fin", r1=0.05, r2=0.0, depth=0.20, loc=(-0.10, 0.10, z + 1.18), verts=12)
    M.assign(fin, M.gold("mq_gold"))
    parts.append(fin)
    # minaret
    mn = cyl("mq_m", r=0.14, depth=1.30, loc=(0.72, -0.44, z + 0.65), verts=16)
    M.assign(mn, M.ceramic("mq_mm", (0.94, 0.90, 0.80, 1)))
    parts.append(mn)
    bal = cyl("mq_bal", r=0.20, depth=0.07, loc=(0.72, -0.44, z + 1.06), verts=20)
    bevel(bal, width=0.015, segments=2)
    M.assign(bal, M.paint("mq_am", TEAL))
    parts.append(bal)
    cap2 = cone("mq_cap", r1=0.15, r2=0.0, depth=0.26, loc=(0.72, -0.44, z + 1.43), verts=16)
    M.assign(cap2, M.paint("mq_dmm", TEAL))
    parts.append(cap2)
    return parts


def lmk_clocktower():
    """Tall civic clock tower."""
    parts = _ground("ct_g", tint=(0.82, 0.70, 0.48, 1))
    parts.append(_slab("ct_f", 1.40, 1.40, PAD, tint=(0.86, 0.82, 0.74, 1)))
    z = PAD + 0.07
    base = cube("ct_b", (0.90, 0.90, 0.30), loc=(0, 0, z + 0.15))
    bevel(base, width=0.03, segments=2)
    M.assign(base, M.ceramic("ct_bm", (0.78, 0.70, 0.56, 1)))
    parts.append(base)
    shaft = cube("ct_s", (0.62, 0.62, 1.30), loc=(0, 0, z + 0.95))
    bevel(shaft, width=0.025, segments=2)
    M.assign(shaft, M.ceramic("ct_sm", (0.92, 0.86, 0.72, 1)))
    parts.append(shaft)
    for i, (dx, dy, rz) in enumerate([(0, -0.33, 0), (0.33, 0, math.pi / 2)]):
        face = cyl("ct_f%d" % i, r=0.20, depth=0.05, loc=(dx, dy, z + 1.34),
                   rot=(math.radians(90), 0, rz), verts=28)
        smooth(face)
        M.assign(face, M.ceramic("ct_fm", (0.97, 0.95, 0.90, 1)))
        parts.append(face)
        rim = torus("ct_r%d" % i, major=0.20, minor=0.026, loc=(dx, dy, z + 1.34),
                    rot=(math.radians(90), 0, rz))
        smooth(rim)
        M.assign(rim, M.gold("ct_gold"))
        parts.append(rim)
    crown = cube("ct_c", (0.76, 0.76, 0.12), loc=(0, 0, z + 1.66))
    bevel(crown, width=0.02, segments=2)
    M.assign(crown, M.ceramic("ct_cm", (0.78, 0.70, 0.56, 1)))
    parts.append(crown)
    roof = cone("ct_rf", r1=0.46, r2=0.0, depth=0.42, loc=(0, 0, z + 1.93), verts=4)
    roof.rotation_euler = (0, 0, math.radians(45))
    M.assign(roof, M.paint("ct_rm", CLAY))
    parts.append(roof)
    return parts


def lmk_monument():
    """Obelisk on a stepped plinth."""
    parts = _ground("mo_g", tint=(0.84, 0.72, 0.50, 1))
    parts.append(_slab("mo_f", 1.70, 1.70, PAD, tint=(0.88, 0.84, 0.76, 1)))
    z = PAD + 0.07
    for i, (w, h) in enumerate([(1.10, 0.14), (0.86, 0.13), (0.64, 0.12)]):
        st = cube("mo_s%d" % i, (w, w, h), loc=(0, 0, z + 0.07 + i * 0.13))
        bevel(st, width=0.02, segments=2)
        M.assign(st, M.ceramic("mo_sm", (0.86, 0.80, 0.68, 1)))
        parts.append(st)
    sh = cone("mo_sh", r1=0.21, r2=0.12, depth=1.18, loc=(0, 0, z + 1.05), verts=4)
    sh.rotation_euler = (0, 0, math.radians(45))
    M.assign(sh, M.ceramic("mo_shm", (0.92, 0.86, 0.72, 1)))
    parts.append(sh)
    tip = cone("mo_t", r1=0.12, r2=0.0, depth=0.26, loc=(0, 0, z + 1.77), verts=4)
    tip.rotation_euler = (0, 0, math.radians(45))
    M.assign(tip, M.gold("mo_gold"))
    parts.append(tip)
    for i, (x, y) in enumerate([(-0.66, -0.66), (0.66, -0.66), (-0.66, 0.66), (0.66, 0.66)]):
        p = cyl("mo_p%d" % i, r=0.055, depth=0.30, loc=(x, y, z + 0.15), verts=10)
        M.assign(p, M.dark_metal("mo_dm"))
        parts.append(p)
        k = sphere("mo_k%d" % i, r=0.055, loc=(x, y, z + 0.32))
        smooth(k)
        M.assign(k, M.gold("mo_gold"))
        parts.append(k)
    return parts


def lmk_market():
    """Souk: three striped stalls along a lane."""
    parts = _ground("mk_g", tint=(0.84, 0.72, 0.50, 1))
    parts.append(_slab("mk_f", 1.80, 1.60, PAD, tint=(0.82, 0.76, 0.64, 1)))
    z = PAD + 0.07
    stripes = [(0.72, 0.18, 0.14, 1), (0.14, 0.42, 0.56, 1), (0.84, 0.62, 0.14, 1)]
    for i, y in enumerate((-0.46, 0.06, 0.58)):
        for j, x in enumerate((-0.44, 0.44)):
            leg = cyl("mk_l%d%d" % (i, j), r=0.025, depth=0.46, loc=(x, y, z + 0.23), verts=8)
            M.assign(leg, M.wood("mk_wood"))
            parts.append(leg)
        counter = cube("mk_c%d" % i, (1.06, 0.26, 0.07), loc=(0, y, z + 0.30))
        bevel(counter, width=0.012, segments=2)
        M.assign(counter, M.wood("mk_wood"))
        parts.append(counter)
        awn = cube("mk_a%d" % i, (1.16, 0.34, 0.05), loc=(0, y - 0.04, z + 0.56))
        awn.rotation_euler = (math.radians(-14), 0, 0)
        M.assign(awn, M.plastic("mk_am%d" % i, stripes[i]))
        parts.append(awn)
        for k in range(3):
            crate = cube("mk_b%d%d" % (i, k), (0.16, 0.14, 0.11),
                         loc=(-0.36 + k * 0.36, y, z + 0.39))
            bevel(crate, width=0.012, segments=2)
            M.assign(crate, M.ceramic("mk_bm%d" % k, [(0.72, 0.34, 0.12, 1),
                                                      (0.40, 0.52, 0.20, 1),
                                                      (0.66, 0.18, 0.18, 1)][k]))
            parts.append(crate)
    return parts


BUILDERS6 = {
    "lmk_fountain": lmk_fountain,
    "lmk_park": lmk_park,
    "lmk_mosque": lmk_mosque,
    "lmk_clocktower": lmk_clocktower,
    "lmk_monument": lmk_monument,
    "lmk_market": lmk_market,
}
