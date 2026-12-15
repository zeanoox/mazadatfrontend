"""Catalogue builders, part 2: cars, gold, watches, real estate, antiques, art.

Design note: at the size these appear in the UI (78–128 px) silhouette and
material do almost all the work, and fine surface detail does none. So these
models go wide rather than deep — a clean, correct outline and the right
substance per item, instead of greeble nobody will ever resolve.
"""
import math

import bpy

import materials as M
from objects import (
    TAU, lathe, prism, cube, cyl, sphere, torus, cone,
    smooth, bevel, subsurf, solidify, _link,
)


def side_profile(name, pts, width, mat=None):
    """Extrude a 2-D side view across the object's width.

    Vehicles, lamps and anything with a strong profile read far better built
    this way than from deformed primitives.
    """
    ob = prism(name, pts, height=width)
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.location = (0, width / 2, 0)
    if mat:
        M.assign(ob, mat)
    return ob


def wheels(positions, r=0.30, w=0.22, rim=True):
    out = []
    for i, (x, z) in enumerate(positions):
        for sgn in (1, -1):
            t = cyl(f"tyre{i}{sgn}", r=r, depth=w, loc=(x, sgn * 0.52, z),
                    rot=(math.radians(90), 0, 0), verts=32)
            smooth(t, 30)
            M.assign(t, M.dark_metal("tyre"))
            out.append(t)
            if rim:
                h = cyl(f"rim{i}{sgn}", r=r * 0.52, depth=w * 1.12,
                        loc=(x, sgn * 0.52, z), rot=(math.radians(90), 0, 0), verts=24)
                smooth(h, 30)
                M.assign(h, M.steel("wheel_rim"))
                out.append(h)
    return out


# ============================== CARS =====================================

def _car(name, body_pts, glass_pts, paint, wheel_pos, width=1.0, extras=None):
    parts = [side_profile(name, body_pts, width, paint)]
    smooth(parts[0], 24)
    bevel(parts[0], 0.03, 2)
    if glass_pts:
        g = side_profile(name + "_glass", glass_pts, width * 0.92, M.glass("car_glass"))
        g.location = (0, width * 0.46, 0.002)
        parts.append(g)
    parts += wheels(wheel_pos)
    if extras:
        parts += extras()
    return parts


def sportscar():
    body = [(-1.50, 0.20), (-1.52, 0.44), (-1.30, 0.56), (-0.70, 0.62),
            (-0.28, 0.96), (0.42, 0.99), (0.98, 0.74), (1.46, 0.62),
            (1.52, 0.34), (1.44, 0.16), (0.95, 0.10), (-0.95, 0.10)]
    glass = [(-0.26, 0.90), (0.40, 0.93), (0.86, 0.72), (-0.60, 0.66)]
    return _car("sportscar", body, glass, M.car_paint("paint_red", (0.58, 0.04, 0.03, 1)),
                [(-0.92, 0.30), (0.96, 0.30)])


def racecar():
    body = [(-1.62, 0.16), (-1.66, 0.34), (-1.20, 0.44), (-0.60, 0.50),
            (-0.20, 0.86), (0.46, 0.88), (0.92, 0.58), (1.50, 0.50),
            (1.62, 0.28), (1.52, 0.12), (0.95, 0.08), (-0.95, 0.08)]
    glass = [(-0.18, 0.80), (0.44, 0.82), (0.82, 0.58), (-0.50, 0.52)]

    def spoiler():
        post = cube("spl_post", (0.10, 0.70, 0.30), loc=(1.42, 0, 0.62))
        wing = cube("spl_wing", (0.44, 1.16, 0.08), loc=(1.46, 0, 0.80))
        for o in (post, wing):
            M.assign(o, M.dark_metal("spoiler"))
        return [post, wing]

    return _car("racecar", body, glass, M.car_paint("paint_yellow", (0.75, 0.46, 0.02, 1)),
                [(-0.98, 0.28), (0.98, 0.28)], extras=spoiler)


def limousine():
    body = [(-2.30, 0.22), (-2.32, 0.50), (-2.05, 0.62), (-1.55, 0.68),
            (-1.25, 1.02), (1.55, 1.04), (1.92, 0.70), (2.28, 0.64),
            (2.32, 0.36), (2.22, 0.18), (1.6, 0.12), (-1.6, 0.12)]
    glass = [(-1.20, 0.96), (1.50, 0.98), (1.80, 0.70), (-1.48, 0.70)]
    return _car("limousine", body, glass, M.car_paint("paint_black", (0.02, 0.02, 0.025, 1)),
                [(-1.62, 0.32), (1.62, 0.32)], width=1.05)


def suv():
    body = [(-1.45, 0.30), (-1.48, 0.62), (-1.30, 0.78), (-1.05, 0.82),
            (-0.95, 1.32), (1.05, 1.34), (1.30, 0.82), (1.46, 0.76),
            (1.48, 0.44), (1.38, 0.22), (0.95, 0.16), (-0.95, 0.16)]
    glass = [(-0.90, 1.26), (1.00, 1.28), (1.18, 0.86), (-1.02, 0.84)]

    def rack():
        bars = []
        for y in (-0.34, 0.34):
            b = cube(f"rack{y}", (1.70, 0.07, 0.07), loc=(0.05, y, 1.40))
            M.assign(b, M.dark_metal("rack"))
            bars.append(b)
        return bars

    return _car("suv", body, glass, M.car_paint("paint_sand", (0.46, 0.34, 0.14, 1)),
                [(-0.98, 0.40), (1.00, 0.40)], width=1.12, extras=rack)


def convertible():
    body = [(-1.48, 0.22), (-1.50, 0.48), (-1.28, 0.60), (-0.66, 0.66),
            (-0.30, 0.70), (0.80, 0.72), (1.30, 0.66), (1.46, 0.60),
            (1.50, 0.34), (1.40, 0.16), (0.95, 0.10), (-0.95, 0.10)]

    def wind():
        w = side_profile("windscreen", [(-0.30, 0.70), (-0.20, 1.06), (-0.06, 1.06), (-0.12, 0.70)],
                         0.86, M.glass("car_glass"))
        w.location = (0, 0.43, 0.002)
        seats = []
        for x in (0.05, 0.52):
            s = cube(f"seat{x}", (0.30, 0.66, 0.34), loc=(x, 0, 0.84))
            bevel(s, 0.04, 2)
            M.assign(s, M.leather("seat_leather", (0.30, 0.17, 0.09, 1)))
            seats.append(s)
        return [w] + seats

    return _car("convertible", body, None, M.car_paint("paint_white", (0.86, 0.86, 0.88, 1)),
                [(-0.92, 0.30), (0.96, 0.30)], extras=wind)


def motorbike():
    parts = []
    for i, x in enumerate((-0.95, 0.95)):
        t = cyl(f"mt{i}", r=0.46, depth=0.18, loc=(x, 0, 0.46),
                rot=(math.radians(90), 0, 0), verts=36)
        smooth(t, 30)
        M.assign(t, M.dark_metal("tyre"))
        parts.append(t)
        h = cyl(f"mr{i}", r=0.24, depth=0.20, loc=(x, 0, 0.46),
                rot=(math.radians(90), 0, 0), verts=28)
        smooth(h, 30)
        M.assign(h, M.steel("wheel_rim"))
        parts.append(h)

    tank = side_profile("mb_tank", [(-0.52, 0.72), (-0.30, 0.98), (0.26, 1.00),
                                    (0.46, 0.80), (0.30, 0.62), (-0.40, 0.60)],
                        0.42, M.car_paint("paint_crimson", (0.55, 0.05, 0.10, 1)))
    smooth(tank, 26)
    bevel(tank, 0.04, 2)
    parts.append(tank)

    seat = side_profile("mb_seat", [(0.28, 0.86), (0.90, 0.88), (1.00, 0.76), (0.34, 0.72)],
                        0.36, M.leather("seat_leather", (0.08, 0.07, 0.07, 1)))
    parts.append(seat)

    engine = cube("mb_engine", (0.52, 0.40, 0.42), loc=(-0.05, 0, 0.44))
    bevel(engine, 0.04, 2)
    M.assign(engine, M.steel("engine"))
    parts.append(engine)

    for ang, loc in ((math.radians(14), (-0.78, 0, 0.78)),):
        fork = cyl("mb_fork", r=0.05, depth=0.92, loc=loc, rot=(0, ang, 0), verts=14)
        M.assign(fork, M.steel("engine"))
        parts.append(fork)
    bar = cyl("mb_bar", r=0.045, depth=0.66, loc=(-0.86, 0, 1.18),
              rot=(math.radians(90), 0, 0), verts=14)
    M.assign(bar, M.dark_metal("bar"))
    parts.append(bar)

    pipe = cyl("mb_pipe", r=0.08, depth=1.10, loc=(0.55, -0.26, 0.40),
               rot=(0, math.radians(90), 0), verts=18)
    smooth(pipe, 30)
    M.assign(pipe, M.steel("chrome"))
    parts.append(pipe)
    return parts


# ============================== GOLD =====================================

def goldbracelet():
    parts = []
    n = 16
    for i in range(n):
        a = TAU * i / n
        link = cube(f"lk{i}", (0.20, 0.13, 0.13),
                    loc=(0.62 * math.cos(a), 0.62 * math.sin(a), 0.14),
                    rot=(0, 0, a + math.pi / 2))
        bevel(link, 0.03, 2)
        M.assign(link, M.gold("gold_link") if i % 2 else M.gold_worn())
        parts.append(link)
    clasp = sphere("br_clasp", r=0.13, loc=(0.62, 0, 0.26), seg=22, rings=12)
    M.assign(clasp, M.gem("ruby_clasp", (0.80, 0.06, 0.16, 1)))
    parts.append(clasp)
    return parts


def _necklace(name, bead_mat, pendant=None):
    """Beads sit on a V-shaped drape, not a shallow arc: a flat arc of small
    spheres reads as a thin white line at card size."""
    parts = []
    n = 26
    for i in range(n):
        t = i / (n - 1)
        a = math.pi * (0.04 + 0.92 * t)
        x = 1.02 * math.cos(a)
        z = 1.22 - 1.18 * math.sin(a) ** 1.45
        p = sphere(f"{name}{i}", r=0.145, loc=(x, 0.0, z), seg=22, rings=14)
        M.assign(p, bead_mat)
        parts.append(p)
    if pendant:
        parts += pendant()
    return parts


def pearlnecklace():
    return _necklace("pearl", M.plastic("pearl", (0.97, 0.95, 0.90, 1)))


def emeraldnecklace():
    def drop():
        g = lathe("emerald", [(0.00, 0.00), (0.26, 0.18), (0.30, 0.46),
                              (0.22, 0.66), (0.00, 0.74)], segments=8)
        g.location = (0, 0, -0.18)
        M.assign(g, M.gem("emerald", (0.06, 0.70, 0.34, 1)))
        bail = torus("bail", major=0.10, minor=0.035, loc=(0, 0, 0.62),
                     rot=(math.radians(90), 0, 0))
        M.assign(bail, M.gold("gold_bail"))
        return [g, bail]
    return _necklace("chain", M.gold("gold_chain"), pendant=drop)


# ============================= WATCHES ===================================

def _watch_case(r=0.66, h=0.21, bezel_mat=None, dial=(0.96, 0.95, 0.91, 1)):
    case = lathe("wcase", [(0.00, 0.00), (r, 0.00), (r + 0.04, 0.05),
                           (r + 0.04, h - 0.04), (r - 0.02, h), (0.00, h)], segments=72)
    smooth(case, 32)
    M.assign(case, M.steel("watch_steel"))
    bez = torus("wbez", major=r - 0.005, minor=0.05, loc=(0, 0, h - 0.005))
    M.assign(bez, bezel_mat or M.gold("gold_bezel"))
    face = cyl("wdial", r=r - 0.06, depth=0.015, loc=(0, 0, h + 0.002), verts=72)
    M.assign(face, M.plastic("dial_face", dial))
    return [case, bez, face]


def _watch_hands(z):
    h1 = cube("wh1", (0.040, 0.34, 0.014), loc=(0, 0.17, z))
    h2 = cube("wh2", (0.030, 0.50, 0.014), loc=(0.17, -0.10, z + 0.008),
              rot=(0, 0, math.radians(-62)))
    pin = cyl("wpin", r=0.035, depth=0.03, loc=(0, 0, z + 0.015), verts=16)
    for o in (h1, h2, pin):
        M.assign(o, M.dark_metal("hand"))
    return [h1, h2, pin]


def _watch_strap(mat=None):
    out = []
    mat = mat or M.leather("watch_strap")
    for sgn in (1, -1):
        for k, (ln, yoff, w, zc) in enumerate([
            (0.34, 0.80, 0.50, 0.150), (0.34, 1.12, 0.44, 0.105), (0.30, 1.40, 0.38, 0.070),
        ]):
            s = cube(f"ws{sgn}{k}", (w, ln, 0.075), loc=(0, sgn * yoff, zc))
            bevel(s, 0.025, 2)
            M.assign(s, mat)
            out.append(s)
        lug = cube(f"wl{sgn}", (0.52, 0.22, 0.10), loc=(0, sgn * 0.66, 0.165))
        bevel(lug, 0.02, 2)
        M.assign(lug, M.steel("watch_steel"))
        out.append(lug)
    return out


def pocketwatch():
    parts = _watch_case(r=0.78, h=0.22)
    parts += _watch_hands(0.23)
    bow = torus("pw_bow", major=0.17, minor=0.045, loc=(0, 0.98, 0.11),
                rot=(math.radians(90), 0, 0))
    M.assign(bow, M.gold("gold_bezel"))
    stem = cyl("pw_stem", r=0.07, depth=0.16, loc=(0, 0.84, 0.11),
               rot=(math.radians(90), 0, 0), verts=18)
    M.assign(stem, M.gold("gold_bezel"))
    parts += [bow, stem]
    for i in range(7):
        a = 0.30 + i * 0.16
        lk = torus(f"pw_ch{i}", major=0.055, minor=0.018,
                   loc=(-0.14 * i - 0.10, 1.12 + 0.02 * i, 0.055),
                   rot=(math.radians(74), 0, a))
        M.assign(lk, M.gold_worn())
        parts.append(lk)
    return parts


def diverwatch():
    parts = _watch_case(r=0.72, h=0.26, bezel_mat=M.paint("bez_blue", (0.03, 0.12, 0.34, 1)),
                        dial=(0.05, 0.06, 0.09, 1))
    for i in range(12):
        a = TAU * i / 12
        pip = cube(f"dp{i}", (0.035, 0.07, 0.012),
                   loc=(0.72 * math.cos(a), 0.72 * math.sin(a), 0.265), rot=(0, 0, -a))
        M.assign(pip, M.plastic("lume", (0.92, 0.95, 0.88, 1)))
        parts.append(pip)
    parts += _watch_hands(0.275)
    parts += _watch_strap(M.dark_metal("rubber_strap"))
    return parts


def chronograph():
    parts = _watch_case(r=0.70, h=0.22)
    for dx, dy in ((-0.30, 0.0), (0.30, 0.0), (0.0, -0.32)):
        sub = cyl(f"sub{dx}{dy}", r=0.17, depth=0.012, loc=(dx, dy, 0.228), verts=40)
        M.assign(sub, M.plastic("subdial", (0.80, 0.78, 0.74, 1)))
        ring = torus(f"subr{dx}{dy}", major=0.17, minor=0.012, loc=(dx, dy, 0.232))
        M.assign(ring, M.dark_metal("subring"))
        parts += [sub, ring]
    for sgn in (1, -1):
        p = cube(f"push{sgn}", (0.10, 0.12, 0.10), loc=(0.78, sgn * 0.26, 0.12))
        M.assign(p, M.steel("watch_steel"))
        parts.append(p)
    parts += _watch_hands(0.236)
    parts += _watch_strap()
    return parts


def skeletonwatch():
    parts = _watch_case(r=0.70, h=0.22, dial=(0.10, 0.09, 0.08, 1))
    for i, (r, n, z) in enumerate([(0.38, 18, 0.228), (0.22, 12, 0.244), (0.30, 15, 0.258)]):
        teeth = []
        for k in range(n):
            a = TAU * k / n
            t = cube(f"g{i}t{k}", (0.055, 0.055, 0.022),
                     loc=(r * math.cos(a) + (0.16 if i == 1 else 0),
                          r * math.sin(a) - (0.14 if i == 2 else 0), z), rot=(0, 0, a))
            M.assign(t, M.gold_worn())
            teeth.append(t)
        hub = cyl(f"g{i}h", r=r * 0.80, depth=0.018,
                  loc=((0.16 if i == 1 else 0), -(0.14 if i == 2 else 0), z), verts=36)
        M.assign(hub, M.gold("gold_wheel"))
        parts += teeth + [hub]
    parts += _watch_hands(0.272)
    parts += _watch_strap()
    return parts


def jewelwatch():
    parts = _watch_case(r=0.66, h=0.21, dial=(0.98, 0.96, 0.93, 1))
    for i in range(22):
        a = TAU * i / 22
        g = sphere(f"jw{i}", r=0.055, loc=(0.665 * math.cos(a), 0.665 * math.sin(a), 0.225),
                   seg=14, rings=8)
        M.assign(g, M.gem("diamond_pave"))
        parts.append(g)
    parts += _watch_hands(0.225)
    parts += _watch_strap(M.gold("gold_bracelet_strap"))
    return parts


# =========================== REAL ESTATE =================================

def palace():
    parts = []
    base = cube("p_base", (2.3, 1.5, 0.95), loc=(0, 0, 0.475))
    bevel(base, 0.03, 2)
    M.assign(base, M.plastic("sandstone", (0.88, 0.76, 0.56, 1)))
    parts.append(base)

    dome = lathe("p_dome", [(0.00, 0.00), (0.58, 0.00), (0.56, 0.22), (0.46, 0.52),
                            (0.26, 0.74), (0.08, 0.84), (0.00, 0.86)], segments=48)
    dome.location = (0, 0, 0.95)
    smooth(dome, 36)
    M.assign(dome, M.gold("gold_dome"))
    parts.append(dome)
    fin = cone("p_fin", r1=0.06, r2=0.0, depth=0.26, loc=(0, 0, 1.92), verts=12)
    M.assign(fin, M.gold("gold_dome"))
    parts.append(fin)

    for x in (-1.08, 1.08):
        tw = cyl(f"p_tw{x}", r=0.21, depth=1.70, loc=(x, 0, 0.85), verts=28)
        smooth(tw, 30)
        M.assign(tw, M.plastic("sandstone", (0.88, 0.76, 0.56, 1)))
        parts.append(tw)
        cap = lathe(f"p_cap{x}", [(0.00, 0.00), (0.24, 0.00), (0.20, 0.14),
                                  (0.10, 0.28), (0.00, 0.34)], segments=28)
        cap.location = (x, 0, 1.70)
        smooth(cap, 36)
        M.assign(cap, M.gold("gold_dome"))
        parts.append(cap)

    door = cube("p_door", (0.40, 0.06, 0.58), loc=(0, -0.76, 0.29))
    M.assign(door, M.wood("door_wood"))
    parts.append(door)
    for x in (-0.72, -0.24, 0.24, 0.72):
        w = cube(f"p_w{x}", (0.22, 0.06, 0.30), loc=(x, -0.76, 0.66))
        M.assign(w, M.gem("window_glass", (0.25, 0.55, 0.85, 1)))
        parts.append(w)
    return parts


def beachvilla():
    parts = []
    deck = cube("bv_deck", (3.0, 2.0, 0.12), loc=(0, 0, 0.06))
    M.assign(deck, M.wood("deck_wood", (0.52, 0.38, 0.22, 1)))
    parts.append(deck)
    for i, (x, y, w, d, h) in enumerate([(-0.55, 0.1, 1.7, 1.5, 1.05), (0.95, -0.2, 1.0, 1.1, 0.75)]):
        b = cube(f"bv_b{i}", (w, d, h), loc=(x, y, 0.12 + h / 2))
        bevel(b, 0.02, 2)
        M.assign(b, M.plastic("villa_white", (0.94, 0.93, 0.90, 1)))
        parts.append(b)
        roof = cube(f"bv_r{i}", (w + 0.16, d + 0.16, 0.07), loc=(x, y, 0.12 + h + 0.03))
        M.assign(roof, M.plastic("villa_roof", (0.80, 0.78, 0.75, 1)))
        parts.append(roof)
    glass = cube("bv_glass", (1.56, 0.05, 0.72), loc=(-0.55, -0.64, 0.56))
    M.assign(glass, M.gem("window_glass", (0.25, 0.55, 0.85, 1)))
    parts.append(glass)
    pool = cube("bv_pool", (1.1, 0.75, 0.08), loc=(0.2, 0.78, 0.14))
    M.assign(pool, M.gem("pool_water", (0.10, 0.62, 0.80, 1)))
    parts.append(pool)
    for i, (x, y) in enumerate([(1.35, 0.72), (-1.30, -0.70)]):
        tr = cyl(f"bv_tr{i}", r=0.045, depth=1.10, loc=(x, y, 0.67), verts=12)
        M.assign(tr, M.wood("palm_trunk", (0.35, 0.24, 0.13, 1)))
        parts.append(tr)
        for k in range(5):
            a = TAU * k / 5
            fr = cube(f"bv_f{i}{k}", (0.44, 0.13, 0.03),
                      loc=(x + 0.22 * math.cos(a), y + 0.22 * math.sin(a), 1.20),
                      rot=(0, math.radians(-16), a))
            M.assign(fr, M.paint("palm_leaf", (0.12, 0.44, 0.18, 1)))
            parts.append(fr)
    return parts


def tower():
    parts = []
    for i in range(5):
        s = 1.0 - i * 0.14
        b = cube(f"tw{i}", (0.95 * s, 0.95 * s, 0.62), loc=(0, 0, 0.31 + i * 0.62))
        bevel(b, 0.02, 2)
        M.assign(b, M.gem("tower_glass", (0.18, 0.42, 0.62, 1)))
        parts.append(b)
        band = cube(f"tb{i}", (0.98 * s, 0.98 * s, 0.05), loc=(0, 0, 0.62 + i * 0.62))
        M.assign(band, M.steel("tower_frame"))
        parts.append(band)
    spire = cone("tw_spire", r1=0.06, r2=0.0, depth=0.70, loc=(0, 0, 3.45), verts=14)
    M.assign(spire, M.steel("tower_frame"))
    parts.append(spire)
    return parts


def island():
    parts = []
    land = lathe("is_land", [(0.00, 0.00), (1.30, 0.00), (1.15, 0.14),
                             (0.80, 0.26), (0.40, 0.33), (0.00, 0.35)], segments=40)
    smooth(land, 40)
    M.assign(land, M.plastic("sand", (0.97, 0.89, 0.64, 1)))
    parts.append(land)
    sea = cyl("is_sea", r=1.95, depth=0.06, loc=(0, 0, 0.03), verts=56)
    M.assign(sea, M.ceramic("sea_water", (0.09, 0.60, 0.84, 1)))
    parts.append(sea)
    for i, (x, y, hgt) in enumerate([(0.18, 0.10, 1.15), (-0.34, -0.22, 0.90)]):
        tr = cyl(f"is_tr{i}", r=0.055, depth=hgt, loc=(x, y, 0.35 + hgt / 2), verts=12)
        M.assign(tr, M.wood("palm_trunk", (0.35, 0.24, 0.13, 1)))
        parts.append(tr)
        for k in range(6):
            a = TAU * k / 6
            fr = cube(f"is_f{i}{k}", (0.50, 0.14, 0.03),
                      loc=(x + 0.25 * math.cos(a), y + 0.25 * math.sin(a), 0.35 + hgt),
                      rot=(0, math.radians(-18), a))
            M.assign(fr, M.paint("palm_leaf", (0.12, 0.46, 0.18, 1)))
            parts.append(fr)
    return parts


def chalet():
    parts = []
    base = cube("ch_base", (1.7, 1.3, 0.70), loc=(0, 0, 0.35))
    M.assign(base, M.wood("chalet_wood", (0.42, 0.26, 0.13, 1)))
    parts.append(base)
    roof = side_profile("ch_roof", [(-1.05, 0.0), (0.0, 0.92), (1.05, 0.0),
                                    (0.86, 0.0), (0.0, 0.74), (-0.86, 0.0)],
                        1.45, M.paint("chalet_roof", (0.26, 0.17, 0.12, 1)))
    roof.location = (0, 0.725, 0.70)
    parts.append(roof)
    snow = side_profile("ch_snow", [(-1.12, 0.0), (0.0, 0.98), (1.12, 0.0),
                                    (1.02, 0.0), (0.0, 0.90), (-1.02, 0.0)],
                        1.50, M.plastic("snow", (0.96, 0.97, 0.99, 1)))
    snow.location = (0, 0.75, 0.74)
    parts.append(snow)
    door = cube("ch_door", (0.32, 0.06, 0.46), loc=(0, -0.66, 0.23))
    M.assign(door, M.wood("door_wood"))
    parts.append(door)
    for x in (-0.52, 0.52):
        w = cube(f"ch_w{x}", (0.26, 0.06, 0.26), loc=(x, -0.66, 0.46))
        M.assign(w, M.emissive("window_warm", (1.0, 0.78, 0.38, 1), 2.4))
        parts.append(w)
    return parts


def castle():
    parts = []
    keep = cube("cs_keep", (1.5, 1.2, 1.25), loc=(0, 0, 0.625))
    M.assign(keep, M.plastic("stone", (0.62, 0.60, 0.57, 1)))
    parts.append(keep)
    for x in (-0.95, 0.95):
        for y in (-0.72, 0.72):
            tw = cyl(f"cs_t{x}{y}", r=0.30, depth=1.85, loc=(x, y, 0.925), verts=24)
            smooth(tw, 30)
            M.assign(tw, M.plastic("stone", (0.66, 0.64, 0.60, 1)))
            parts.append(tw)
            rf = cone(f"cs_r{x}{y}", r1=0.38, r2=0.0, depth=0.56, loc=(x, y, 2.12), verts=20)
            M.assign(rf, M.paint("castle_roof", (0.52, 0.12, 0.14, 1)))
            parts.append(rf)
    for i in range(7):
        m = cube(f"cs_m{i}", (0.16, 1.24, 0.18), loc=(-0.65 + i * 0.22, 0, 1.34))
        M.assign(m, M.plastic("stone", (0.62, 0.60, 0.57, 1)))
        parts.append(m)
    gate = cube("cs_gate", (0.42, 0.06, 0.62), loc=(0, -0.62, 0.31))
    M.assign(gate, M.wood("door_wood"))
    parts.append(gate)
    return parts


# ============================= ANTIQUES ==================================

def sword():
    parts = []
    blade_pts = []
    n = 26
    for i in range(n + 1):           # curved sabre back
        t = i / n
        blade_pts.append((t * 2.5, 0.10 + 0.34 * math.sin(t * 1.5)))
    for i in range(n, -1, -1):       # cutting edge
        t = i / n
        blade_pts.append((t * 2.5, 0.01 + 0.30 * math.sin(t * 1.5) - 0.085))
    blade = prism("sw_blade", blade_pts, height=0.045)
    blade.rotation_euler = (math.radians(90), 0, 0)
    blade.location = (-0.9, 0.022, 0.55)
    M.assign(blade, M.steel("damascus"))
    parts.append(blade)

    guard = cube("sw_guard", (0.09, 0.56, 0.11), loc=(-0.92, 0, 0.60))
    bevel(guard, 0.02, 2)
    M.assign(guard, M.gold("gold_hilt"))
    parts.append(guard)
    grip = cyl("sw_grip", r=0.075, depth=0.52, loc=(-1.22, 0, 0.60),
               rot=(0, math.radians(90), 0), verts=20)
    smooth(grip, 30)
    M.assign(grip, M.leather("grip_leather", (0.22, 0.10, 0.05, 1)))
    parts.append(grip)
    pommel = sphere("sw_pom", r=0.12, loc=(-1.52, 0, 0.60), seg=22, rings=14)
    M.assign(pommel, M.gold("gold_hilt"))
    parts.append(pommel)
    return parts


def scroll():
    parts = []
    sheet = cube("sc_sheet", (1.5, 0.95, 0.03), loc=(0, 0, 0.14))
    M.assign(sheet, M.plastic("parchment", (0.90, 0.83, 0.65, 1)))
    parts.append(sheet)
    for x in (-0.78, 0.78):
        r = cyl(f"sc_r{x}", r=0.15, depth=1.05, loc=(x, 0, 0.15),
                rot=(math.radians(90), 0, 0), verts=28)
        smooth(r, 30)
        M.assign(r, M.plastic("parchment", (0.86, 0.78, 0.60, 1)))
        parts.append(r)
        for sgn in (1, -1):
            k = cyl(f"sc_k{x}{sgn}", r=0.05, depth=0.12, loc=(x, sgn * 0.56, 0.15),
                    rot=(math.radians(90), 0, 0), verts=14)
            M.assign(k, M.wood("scroll_rod"))
            parts.append(k)
    for i in range(5):
        ln = cube(f"sc_t{i}", (1.05 - 0.07 * i, 0.035, 0.004),
                  loc=(0, 0.30 - i * 0.15, 0.156))
        M.assign(ln, M.paint("ink", (0.12, 0.08, 0.05, 1)))
        parts.append(ln)
    return parts


def ancientcoin():
    body = lathe("ac", [(0.00, 0.00), (0.86, 0.00), (0.92, 0.04),
                        (0.86, 0.13), (0.00, 0.13)], segments=40)
    smooth(body, 30)
    M.assign(body, M.gold_worn("gold_patina"))
    ring = torus("ac_r", major=0.62, minor=0.035, loc=(0, 0, 0.132))
    M.assign(ring, M.gold_worn("gold_patina"))
    marks = []
    for i in range(6):
        a = TAU * i / 6
        m = cube(f"ac_m{i}", (0.16, 0.05, 0.03),
                 loc=(0.34 * math.cos(a), 0.34 * math.sin(a), 0.14), rot=(0, 0, a))
        M.assign(m, M.gold_worn("gold_patina"))
        marks.append(m)
    return [body, ring] + marks


def copperpot():
    body = lathe("cp", [(0.00, 0.00), (0.34, 0.00), (0.40, 0.08), (0.62, 0.38),
                        (0.68, 0.66), (0.58, 0.92), (0.40, 1.06), (0.34, 1.18),
                        (0.42, 1.26), (0.38, 1.30), (0.30, 1.24), (0.30, 1.08),
                        (0.50, 0.92), (0.58, 0.66), (0.52, 0.38), (0.30, 0.10),
                        (0.00, 0.10)], segments=56, close_top=False)
    smooth(body, 34)
    M.assign(body, M.gold("copper", (0.72, 0.32, 0.12, 1)))
    parts = [body]
    spout = cyl("cp_spout", r=0.075, depth=0.72, loc=(0.62, 0, 0.92),
                rot=(0, math.radians(52), 0), verts=18)
    smooth(spout, 30)
    M.assign(spout, M.gold("copper", (0.72, 0.32, 0.12, 1)))
    parts.append(spout)
    handle = torus("cp_h", major=0.30, minor=0.05, loc=(-0.62, 0, 0.72),
                   rot=(0, math.radians(90), 0))
    M.assign(handle, M.gold("copper", (0.72, 0.32, 0.12, 1)))
    parts.append(handle)
    lid = lathe("cp_lid", [(0.00, 0.00), (0.34, 0.00), (0.28, 0.10), (0.10, 0.16), (0.00, 0.17)],
                segments=40)
    lid.location = (0, 0, 1.30)
    smooth(lid, 34)
    M.assign(lid, M.gold("copper", (0.72, 0.32, 0.12, 1)))
    parts.append(lid)
    return parts


def carpet():
    parts = []
    base = cube("cr_base", (2.2, 1.5, 0.05), loc=(0, 0, 0.025))
    M.assign(base, M.paint("rug_red", (0.45, 0.07, 0.09, 1)))
    parts.append(base)
    border = cube("cr_b", (1.94, 1.26, 0.056), loc=(0, 0, 0.028))
    M.assign(border, M.paint("rug_gold", (0.62, 0.44, 0.12, 1)))
    parts.append(border)
    field = cube("cr_f", (1.74, 1.08, 0.058), loc=(0, 0, 0.030))
    M.assign(field, M.paint("rug_navy", (0.07, 0.11, 0.30, 1)))
    parts.append(field)
    for i in range(3):
        med = lathe(f"cr_m{i}", [(0.00, 0.00), (0.22, 0.00), (0.00, 0.02)], segments=8)
        med.location = (-0.56 + i * 0.56, 0, 0.059)
        med.scale = (1.0, 0.75, 1.0)
        M.assign(med, M.paint("rug_gold", (0.70, 0.52, 0.16, 1)))
        parts.append(med)
    for sgn in (1, -1):
        for k in range(16):
            fr = cube(f"cr_t{sgn}{k}", (0.03, 0.10, 0.02),
                      loc=(-1.05 + k * 0.14, sgn * 0.80, 0.02))
            M.assign(fr, M.plastic("fringe", (0.86, 0.80, 0.66, 1)))
            parts.append(fr)
    return parts


# =============================== ART =====================================

def painting():
    parts = []
    frame = cube("pt_frame", (1.6, 0.10, 1.25), loc=(0, 0, 0.625))
    bevel(frame, 0.035, 3)
    M.assign(frame, M.gold("gold_frame"))
    parts.append(frame)
    canvas = cube("pt_canvas", (1.32, 0.04, 0.97), loc=(0, -0.045, 0.625))
    M.assign(canvas, M.plastic("canvas", (0.72, 0.80, 0.84, 1)))
    parts.append(canvas)
    hills = cube("pt_hill", (1.30, 0.03, 0.34), loc=(0, -0.062, 0.40))
    M.assign(hills, M.paint("paint_green", (0.14, 0.38, 0.22, 1)))
    parts.append(hills)
    sun = cyl("pt_sun", r=0.17, depth=0.02, loc=(0.34, -0.065, 0.86),
              rot=(math.radians(90), 0, 0), verts=28)
    M.assign(sun, M.paint("paint_sun", (0.92, 0.66, 0.16, 1)))
    parts.append(sun)
    return parts


def bronzestatue():
    parts = []
    plinth = cube("bs_p", (0.72, 0.72, 0.26), loc=(0, 0, 0.13))
    bevel(plinth, 0.02, 2)
    M.assign(plinth, M.plastic("marble_dark", (0.16, 0.15, 0.14, 1)))
    parts.append(plinth)
    body = lathe("bs_b", [(0.00, 0.00), (0.26, 0.00), (0.22, 0.30), (0.17, 0.72),
                          (0.21, 1.00), (0.15, 1.22), (0.00, 1.26)], segments=36)
    body.location = (0, 0, 0.26)
    smooth(body, 36)
    M.assign(body, M.gold("bronze", (0.46, 0.30, 0.12, 1)))
    parts.append(body)
    head = sphere("bs_h", r=0.17, loc=(0, 0, 1.62), seg=24, rings=14)
    M.assign(head, M.gold("bronze", (0.46, 0.30, 0.12, 1)))
    parts.append(head)
    for sgn in (1, -1):
        arm = cyl(f"bs_a{sgn}", r=0.06, depth=0.60, loc=(sgn * 0.22, 0, 1.18),
                  rot=(0, math.radians(sgn * 22), 0), verts=14)
        smooth(arm, 30)
        M.assign(arm, M.gold("bronze", (0.46, 0.30, 0.12, 1)))
        parts.append(arm)
    return parts


def calligraphy():
    parts = []
    frame = cube("cg_f", (1.25, 0.09, 1.55), loc=(0, 0, 0.775))
    bevel(frame, 0.03, 3)
    M.assign(frame, M.wood("frame_dark", (0.20, 0.11, 0.05, 1)))
    parts.append(frame)
    paper = cube("cg_p", (1.02, 0.04, 1.32), loc=(0, -0.04, 0.775))
    M.assign(paper, M.plastic("parchment", (0.93, 0.88, 0.74, 1)))
    parts.append(paper)
    strokes = [(0.0, 1.10, 0.70, 0.07, 0), (0.12, 0.86, 0.52, 0.06, 18),
               (-0.10, 0.62, 0.60, 0.06, -12), (0.05, 0.38, 0.44, 0.055, 8)]
    for i, (x, z, w, h, rot) in enumerate(strokes):
        s = cube(f"cg_s{i}", (w, 0.02, h), loc=(x, -0.062, z), rot=(0, math.radians(rot), 0))
        M.assign(s, M.paint("ink", (0.06, 0.05, 0.04, 1)))
        parts.append(s)
    seal = cube("cg_seal", (0.13, 0.02, 0.13), loc=(-0.34, -0.062, 0.20))
    M.assign(seal, M.paint("seal_red", (0.62, 0.08, 0.08, 1)))
    parts.append(seal)
    return parts


def marblesculpture():
    parts = []
    base = cyl("ms_b", r=0.46, depth=0.18, loc=(0, 0, 0.09), verts=40)
    M.assign(base, M.plastic("marble_grey", (0.78, 0.77, 0.74, 1)))
    parts.append(base)
    form = lathe("ms_f", [(0.00, 0.00), (0.34, 0.00), (0.22, 0.34), (0.34, 0.68),
                          (0.20, 1.02), (0.28, 1.26), (0.00, 1.40)], segments=44)
    form.location = (0, 0, 0.18)
    smooth(form, 40)
    M.assign(form, M.plastic("marble_white", (0.93, 0.92, 0.89, 1)))
    parts.append(form)
    ring = torus("ms_r", major=0.34, minor=0.065, loc=(0, 0, 1.02),
                 rot=(math.radians(68), 0, math.radians(20)))
    M.assign(ring, M.plastic("marble_white", (0.93, 0.92, 0.89, 1)))
    parts.append(ring)
    return parts


def mosaic():
    parts = []
    back = cube("mo_b", (1.6, 0.08, 1.15), loc=(0, 0, 0.575))
    M.assign(back, M.plastic("mortar", (0.68, 0.64, 0.58, 1)))
    parts.append(back)
    cols = [(0.72, 0.20, 0.14, 1), (0.14, 0.42, 0.58, 1), (0.86, 0.68, 0.20, 1),
            (0.20, 0.48, 0.28, 1), (0.90, 0.88, 0.82, 1)]
    for r in range(9):
        for c in range(13):
            x = -0.72 + c * 0.12
            z = 0.10 + r * 0.12
            idx = (r * 5 + c * 3 + (r * c) % 4) % len(cols)
            t = cube(f"mo{r}{c}", (0.10, 0.03, 0.10), loc=(x, -0.05, z))
            M.assign(t, M.ceramic(f"tile{idx}", cols[idx]))
            parts.append(t)
    return parts


def stamp():
    parts = []
    body = cube("st_b", (1.05, 0.03, 1.30), loc=(0, 0, 0.65))
    M.assign(body, M.plastic("stamp_paper", (0.94, 0.90, 0.80, 1)))
    parts.append(body)
    inner = cube("st_i", (0.80, 0.035, 1.00), loc=(0, -0.004, 0.68))
    M.assign(inner, M.paint("stamp_ink", (0.18, 0.36, 0.52, 1)))
    parts.append(inner)
    face = cyl("st_f", r=0.22, depth=0.02, loc=(0, -0.026, 0.76),
               rot=(math.radians(90), 0, 0), verts=28)
    M.assign(face, M.paint("stamp_face", (0.86, 0.80, 0.68, 1)))
    parts.append(face)
    # perforations: little notches around the border
    for i in range(9):
        for sgn in (1, -1):
            n = cyl(f"st_pv{i}{sgn}", r=0.045, depth=0.05,
                    loc=(sgn * 0.525, 0, 0.10 + i * 0.1375), verts=10)
            M.assign(n, M.plastic("stamp_paper", (0.94, 0.90, 0.80, 1)))
            parts.append(n)
    for i in range(7):
        for sgn in (1, -1):
            n = cyl(f"st_ph{i}{sgn}", r=0.045, depth=0.05,
                    loc=(-0.45 + i * 0.15, 0, 0.65 + sgn * 0.65), verts=10)
            M.assign(n, M.plastic("stamp_paper", (0.94, 0.90, 0.80, 1)))
            parts.append(n)
    return parts


BUILDERS2 = {
    "sportscar": sportscar, "racecar": racecar, "limousine": limousine,
    "suv": suv, "convertible": convertible, "motorbike": motorbike,
    "goldbracelet": goldbracelet, "pearlnecklace": pearlnecklace,
    "emeraldnecklace": emeraldnecklace,
    "pocketwatch": pocketwatch, "diverwatch": diverwatch,
    "chronograph": chronograph, "skeletonwatch": skeletonwatch, "jewelwatch": jewelwatch,
    "palace": palace, "beachvilla": beachvilla, "tower": tower,
    "island": island, "chalet": chalet, "castle": castle,
    "sword": sword, "scroll": scroll, "ancientcoin": ancientcoin,
    "copperpot": copperpot, "carpet": carpet,
    "painting": painting, "bronzestatue": bronzestatue, "calligraphy": calligraphy,
    "marblesculpture": marblesculpture, "mosaic": mosaic, "stamp": stamp,
}
