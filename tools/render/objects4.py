"""Catalogue builders, part 4: the remaining junk-tier items.

The JUNK list in db.js holds 15 entries, not the 9 a truncated read suggested —
so the real catalogue is 15 + (7 categories x 6 bases x 3 tiers) = 141 rows
over 57 unique objects. These six close the gap.
"""
import math

import bpy

import materials as M
from objects import (
    TAU, lathe, prism, cube, cyl, sphere, torus, cone,
    smooth, bevel, subsurf, solidify, _link,
)
from objects2 import side_profile


def woodenchair():
    parts = []
    seat = cube("wc_s", (0.92, 0.88, 0.09), loc=(0, 0, 0.78))
    bevel(seat, 0.025, 2)
    M.assign(seat, M.wood("chair_wood", (0.40, 0.24, 0.11, 1)))
    parts.append(seat)
    for i, (x, y) in enumerate([(-0.38, -0.34), (0.38, -0.34), (-0.38, 0.34), (0.38, 0.34)]):
        lg = cyl(f"wc_l{i}", r=0.055, depth=0.78, loc=(x, y, 0.39), verts=14)
        smooth(lg, 30)
        M.assign(lg, M.wood("chair_wood", (0.36, 0.21, 0.10, 1)))
        parts.append(lg)
    for x in (-0.38, 0.38):
        p = cyl(f"wc_p{x}", r=0.05, depth=0.82, loc=(x, 0.38, 1.22), verts=14)
        smooth(p, 30)
        M.assign(p, M.wood("chair_wood", (0.36, 0.21, 0.10, 1)))
        parts.append(p)
    for i, z in enumerate((1.12, 1.38, 1.58)):
        sl = cube(f"wc_b{i}", (0.80, 0.06, 0.12), loc=(0, 0.38, z))
        bevel(sl, 0.02, 2)
        M.assign(sl, M.wood("chair_wood", (0.42, 0.26, 0.12, 1)))
        parts.append(sl)
    return parts


def radio():
    parts = []
    body = cube("rd_b", (1.35, 0.60, 0.86), loc=(0, 0, 0.43))
    bevel(body, 0.06, 3)
    M.assign(body, M.wood("radio_wood", (0.34, 0.19, 0.08, 1)))
    parts.append(body)
    grille = cube("rd_g", (0.66, 0.04, 0.52), loc=(-0.28, -0.30, 0.46))
    M.assign(grille, M.plastic("radio_cloth", (0.70, 0.62, 0.46, 1)))
    parts.append(grille)
    for i in range(7):
        sl = cube(f"rd_s{i}", (0.60, 0.03, 0.03), loc=(-0.28, -0.325, 0.26 + i * 0.07))
        M.assign(sl, M.wood("radio_wood", (0.24, 0.13, 0.06, 1)))
        parts.append(sl)
    dial = cyl("rd_d", r=0.20, depth=0.03, loc=(0.36, -0.31, 0.58),
               rot=(math.radians(90), 0, 0), verts=32)
    M.assign(dial, M.plastic("radio_dial", (0.90, 0.86, 0.72, 1)))
    parts.append(dial)
    ring = torus("rd_r", major=0.21, minor=0.022, loc=(0.36, -0.315, 0.58),
                 rot=(math.radians(90), 0, 0))
    M.assign(ring, M.gold_worn())
    parts.append(ring)
    for i, z in enumerate((0.22, 0.34)):
        k = cyl(f"rd_k{i}", r=0.07, depth=0.07, loc=(0.36, -0.33, z),
                rot=(math.radians(90), 0, 0), verts=18)
        smooth(k, 30)
        M.assign(k, M.dark_metal("radio_knob"))
        parts.append(k)
    ant = cyl("rd_a", r=0.016, depth=0.95, loc=(0.52, 0.18, 1.30),
              rot=(0, math.radians(12), 0), verts=10)
    M.assign(ant, M.steel("antenna"))
    parts.append(ant)
    return parts


def bookbox():
    parts = []
    crate = cube("bb_c", (1.25, 0.90, 0.52), loc=(0, 0, 0.26))
    bevel(crate, 0.02, 2)
    M.assign(crate, M.wood("crate_wood", (0.48, 0.32, 0.16, 1)))
    parts.append(crate)
    cols = [(0.52, 0.11, 0.10, 1), (0.10, 0.26, 0.48, 1), (0.14, 0.36, 0.18, 1),
            (0.46, 0.34, 0.08, 1), (0.30, 0.10, 0.34, 1)]
    for i in range(6):                       # upright books in the crate
        x = -0.48 + i * 0.19
        h = 0.62 + (i % 3) * 0.08
        b = cube(f"bb_b{i}", (0.15, 0.74, h), loc=(x, 0, 0.26 + h / 2),
                 rot=(0, math.radians(-5 + (i % 4) * 3), 0))
        M.assign(b, M.plastic(f"book{i % 5}", cols[i % 5]))
        parts.append(b)
        pg = cube(f"bb_p{i}", (0.10, 0.70, h - 0.06), loc=(x + 0.03, 0, 0.26 + h / 2),
                  rot=(0, math.radians(-5 + (i % 4) * 3), 0))
        M.assign(pg, M.plastic("pages", (0.90, 0.87, 0.78, 1)))
        parts.append(pg)
    top = cube("bb_t", (0.78, 0.56, 0.11), loc=(0.10, 0.04, 0.98), rot=(0, 0, math.radians(14)))
    M.assign(top, M.plastic("book_top", (0.22, 0.14, 0.40, 1)))
    parts.append(top)
    return parts


def bicycle():
    parts = []
    for i, x in enumerate((-1.05, 1.05)):
        t = torus(f"bc_t{i}", major=0.62, minor=0.07, loc=(x, 0, 0.62),
                  rot=(math.radians(90), 0, 0), ms=44, ms2=14)
        M.assign(t, M.dark_metal("bike_tyre"))
        parts.append(t)
        hub = cyl(f"bc_h{i}", r=0.08, depth=0.10, loc=(x, 0, 0.62),
                  rot=(math.radians(90), 0, 0), verts=16)
        M.assign(hub, M.steel("bike_hub"))
        parts.append(hub)
        for k in range(10):                  # spokes
            a = TAU * k / 10
            sp = cube(f"bc_s{i}{k}", (0.022, 0.022, 1.14),
                      loc=(x, 0, 0.62), rot=(0, 0, 0))
            sp.rotation_euler = (0, a, 0)
            sp.location = (x, 0, 0.62)
            M.assign(sp, M.steel("bike_spoke"))
            parts.append(sp)

    tubes = [((-0.30, 0.0, 1.10), 1.55, (0, math.radians(76), 0)),
             ((0.30, 0.0, 0.86), 1.30, (0, math.radians(104), 0)),
             ((0.52, 0.0, 1.00), 1.00, (0, math.radians(28), 0)),
             ((-0.62, 0.0, 0.92), 1.00, (0, math.radians(-26), 0))]
    for i, (loc, ln, rot) in enumerate(tubes):
        tb = cyl(f"bc_f{i}", r=0.045, depth=ln, loc=loc, rot=rot, verts=14)
        smooth(tb, 30)
        M.assign(tb, M.car_paint("bike_rust", (0.38, 0.17, 0.07, 1)))
        parts.append(tb)

    saddle = cube("bc_sd", (0.44, 0.17, 0.09), loc=(0.34, 0, 1.52))
    bevel(saddle, 0.04, 3)
    M.assign(saddle, M.leather("saddle", (0.16, 0.09, 0.05, 1)))
    parts.append(saddle)
    bar = cyl("bc_bar", r=0.035, depth=0.62, loc=(-0.72, 0, 1.46),
              rot=(math.radians(90), 0, 0), verts=12)
    M.assign(bar, M.dark_metal("bike_bar"))
    parts.append(bar)
    crank = cyl("bc_cr", r=0.17, depth=0.05, loc=(0.02, 0, 0.44),
                rot=(math.radians(90), 0, 0), verts=22)
    M.assign(crank, M.steel("bike_hub"))
    parts.append(crank)
    return parts


def oldtv():
    parts = []
    body = side_profile("tv_b", [(-0.78, 0.0), (0.78, 0.0), (0.86, 0.18),
                                 (0.86, 1.00), (-0.86, 1.00), (-0.78, 0.18)],
                        1.00, M.plastic("tv_case", (0.46, 0.34, 0.22, 1)))
    bevel(body, 0.05, 3)
    parts.append(body)
    bez = cube("tv_bz", (1.30, 0.06, 0.86), loc=(-0.08, -0.52, 0.56))
    bevel(bez, 0.05, 3)
    M.assign(bez, M.plastic("tv_bezel", (0.34, 0.25, 0.16, 1)))
    parts.append(bez)
    screen = cube("tv_s", (1.08, 0.05, 0.70), loc=(-0.08, -0.545, 0.56))
    bevel(screen, 0.09, 4)
    M.assign(screen, M.gem("tv_glass", (0.12, 0.16, 0.20, 1)))
    parts.append(screen)
    for i, z in enumerate((0.72, 0.52, 0.32)):
        k = cyl(f"tv_k{i}", r=0.075, depth=0.08, loc=(0.70, -0.52, z),
                rot=(math.radians(90), 0, 0), verts=18)
        smooth(k, 30)
        M.assign(k, M.plastic("tv_knob", (0.20, 0.16, 0.12, 1)))
        parts.append(k)
    for sgn, ang in ((1, 28), (-1, -28)):
        ant = cyl(f"tv_a{sgn}", r=0.018, depth=1.25, loc=(sgn * 0.34, 0.18, 1.52),
                  rot=(0, math.radians(ang), 0), verts=10)
        M.assign(ant, M.steel("antenna"))
        parts.append(ant)
    for x in (-0.62, 0.62):
        ft = cube(f"tv_f{x}", (0.16, 0.16, 0.14), loc=(x, 0, -0.07))
        M.assign(ft, M.dark_metal("tv_foot"))
        parts.append(ft)
    return parts


def landline():
    parts = []
    base = side_profile("ll_b", [(-0.80, 0.0), (0.80, 0.0), (0.72, 0.30), (-0.72, 0.34)],
                        0.86, M.plastic("phone_body", (0.12, 0.11, 0.12, 1)))
    bevel(base, 0.05, 3)
    parts.append(base)
    dial = cyl("ll_d", r=0.30, depth=0.06, loc=(0.10, 0.02, 0.33), verts=40)
    M.assign(dial, M.plastic("phone_dial", (0.86, 0.84, 0.80, 1)))
    parts.append(dial)
    for i in range(10):
        a = TAU * i / 10 + 0.4
        h = cyl(f"ll_h{i}", r=0.045, depth=0.08, loc=(0.10 + 0.20 * math.cos(a),
                                                      0.02 + 0.20 * math.sin(a), 0.345), verts=12)
        M.assign(h, M.plastic("phone_body", (0.10, 0.09, 0.10, 1)))
        parts.append(h)
    for x in (-0.46, 0.50):
        cr = cube(f"ll_c{x}", (0.16, 0.20, 0.14), loc=(x, 0, 0.40))
        bevel(cr, 0.03, 2)
        M.assign(cr, M.plastic("phone_body", (0.14, 0.13, 0.14, 1)))
        parts.append(cr)
    handle = cube("ll_hb", (1.10, 0.17, 0.13), loc=(0.02, 0, 0.56))
    bevel(handle, 0.05, 3)
    M.assign(handle, M.plastic("phone_handset", (0.10, 0.09, 0.10, 1)))
    parts.append(handle)
    for x in (-0.50, 0.54):
        cap = cyl(f"ll_e{x}", r=0.17, depth=0.16, loc=(x, 0, 0.58), verts=24)
        smooth(cap, 30)
        M.assign(cap, M.plastic("phone_handset", (0.13, 0.12, 0.13, 1)))
        parts.append(cap)
    for i in range(5):                        # coiled cord
        a = TAU * i / 2.2
        c = torus(f"ll_cd{i}", major=0.10, minor=0.022,
                  loc=(0.86 + i * 0.05, 0.10 + 0.04 * math.sin(a), 0.22),
                  rot=(0, math.radians(80), 0))
        M.assign(c, M.plastic("phone_body", (0.12, 0.11, 0.12, 1)))
        parts.append(c)
    return parts


BUILDERS4 = {
    "woodenchair": woodenchair,
    "radio": radio,
    "bookbox": bookbox,
    "bicycle": bicycle,
    "oldtv": oldtv,
    "landline": landline,
}
