"""Catalogue builders, part 3: treasures, junk, lot containers, cities, characters.

City pins are deliberately generic landmark *forms* — a pyramid, a dhow sail,
a cedar, a domed mosque — rather than portraits of specific named buildings.
They read instantly at pin size and carry no real-world branding.
"""
import math

import bpy

import materials as M
from objects import (
    TAU, lathe, prism, cube, cyl, sphere, torus, cone,
    smooth, bevel, subsurf, solidify, _link,
)
from objects2 import side_profile


# ============================= TREASURES =================================

def _brilliant(name, tint, scale=1.0, facets=10):
    """Round brilliant cut: table, crown, girdle, pavilion point."""
    g = lathe(name, [(0.00, 0.00), (0.34, 0.26), (0.44, 0.38), (0.40, 0.50), (0.00, 0.54)],
              segments=facets, close_bottom=False)
    g.scale = (scale, scale, scale)
    M.assign(g, M.gem(name + "_mat", tint))
    return g


def ruby():
    g = _brilliant("ruby", (0.72, 0.03, 0.12, 1), scale=1.45)
    g.location = (0, 0, 0.02)
    return [g]


def blackpearl():
    p = sphere("bp", r=0.62, loc=(0, 0, 0.62), seg=40, rings=22)
    M.assign(p, M.plastic("black_pearl", (0.06, 0.06, 0.08, 1)))
    p.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.08
    p.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = 1.0
    stand = torus("bp_st", major=0.40, minor=0.07, loc=(0, 0, 0.07))
    M.assign(stand, M.gold("gold_stand"))
    return [p, stand]


def treasuremap():
    parts = []
    sheet = cube("tm_s", (1.55, 1.10, 0.028), loc=(0, 0, 0.12))
    M.assign(sheet, M.plastic("old_paper", (0.88, 0.79, 0.58, 1)))
    parts.append(sheet)
    roll = cyl("tm_r", r=0.13, depth=1.12, loc=(0.80, 0, 0.13),
               rot=(math.radians(90), 0, 0), verts=26)
    smooth(roll, 30)
    M.assign(roll, M.plastic("old_paper", (0.85, 0.75, 0.55, 1)))
    parts.append(roll)
    # dashed route + an X
    for i in range(7):
        d = cube(f"tm_d{i}", (0.09, 0.035, 0.006),
                 loc=(-0.58 + i * 0.16, -0.26 + 0.12 * math.sin(i * 1.1), 0.136),
                 rot=(0, 0, math.radians(18 * math.cos(i * 1.1))))
        M.assign(d, M.paint("map_ink", (0.30, 0.14, 0.06, 1)))
        parts.append(d)
    for rot in (38, -38):
        x = cube(f"tm_x{rot}", (0.26, 0.05, 0.007), loc=(0.52, 0.22, 0.137),
                 rot=(0, 0, math.radians(rot)))
        M.assign(x, M.paint("map_x", (0.62, 0.08, 0.06, 1)))
        parts.append(x)
    return parts


def magiclamp():
    parts = []
    body = lathe("ml_b", [(0.00, 0.00), (0.30, 0.00), (0.38, 0.06), (0.62, 0.22),
                          (0.70, 0.40), (0.60, 0.56), (0.38, 0.64), (0.30, 0.70),
                          (0.00, 0.72)], segments=48)
    smooth(body, 36)
    M.assign(body, M.gold("gold_lamp"))
    parts.append(body)
    spout_pts = [(0.0, 0.0), (0.95, 0.30), (1.02, 0.42), (0.86, 0.40), (0.0, 0.14)]
    spout = prism("ml_sp", spout_pts, height=0.20)
    spout.rotation_euler = (math.radians(90), 0, 0)
    spout.location = (0.52, 0.10, 0.30)
    M.assign(spout, M.gold("gold_lamp"))
    parts.append(spout)
    handle = torus("ml_h", major=0.30, minor=0.055, loc=(-0.68, 0, 0.42),
                   rot=(0, math.radians(90), 0))
    M.assign(handle, M.gold("gold_lamp"))
    parts.append(handle)
    knob = lathe("ml_k", [(0.00, 0.00), (0.16, 0.02), (0.10, 0.14), (0.00, 0.20)], segments=24)
    knob.location = (0, 0, 0.72)
    smooth(knob, 34)
    M.assign(knob, M.gold("gold_lamp"))
    parts.append(knob)
    return parts


def meteorite():
    rock = sphere("mt", r=0.72, loc=(0, 0, 0.66), seg=26, rings=16)
    for v in rock.data.vertices:          # deterministic pitting
        n = math.sin(v.co.x * 7.1) * math.cos(v.co.y * 5.7) * math.sin(v.co.z * 6.3)
        v.co *= 1.0 + 0.17 * n
    smooth(rock, 26)
    M.assign(rock, M.plastic("meteor_rock", (0.11, 0.10, 0.10, 1)))
    parts = [rock]
    for i, (x, y, z) in enumerate([(0.30, 0.16, 0.90), (-0.26, -0.22, 0.72), (0.08, 0.34, 0.44)]):
        v = sphere(f"mt_v{i}", r=0.11, loc=(x, y, z), seg=14, rings=8)
        M.assign(v, M.gold("meteor_metal", (0.62, 0.52, 0.34, 1)))
        parts.append(v)
    return parts


# =============================== JUNK ====================================

def typewriter():
    parts = []
    body = side_profile("tw_b", [(-0.80, 0.0), (-0.86, 0.26), (-0.62, 0.42),
                                 (0.30, 0.52), (0.62, 0.86), (0.86, 0.86),
                                 (0.86, 0.14), (0.70, 0.0)],
                        1.25, M.plastic("tw_black", (0.09, 0.09, 0.10, 1)))
    bevel(body, 0.03, 2)
    parts.append(body)
    platen = cyl("tw_pl", r=0.16, depth=1.18, loc=(0.52, 0, 0.92),
                 rot=(math.radians(90), 0, 0), verts=28)
    smooth(platen, 30)
    M.assign(platen, M.dark_metal("platen"))
    parts.append(platen)
    paper = cube("tw_pa", (0.62, 0.95, 0.02), loc=(0.60, 0, 1.28), rot=(0, math.radians(-12), 0))
    M.assign(paper, M.plastic("paper", (0.95, 0.94, 0.90, 1)))
    parts.append(paper)
    for r in range(4):
        for c in range(10):
            k = cyl(f"tw_k{r}{c}", r=0.045, depth=0.05,
                    loc=(-0.62 + r * 0.22, -0.50 + c * 0.11, 0.46 + r * 0.03), verts=12)
            M.assign(k, M.plastic("key", (0.88, 0.86, 0.82, 1)) if (r + c) % 7 else
                     M.plastic("key_dark", (0.20, 0.20, 0.22, 1)))
            parts.append(k)
    return parts


def flatiron():
    parts = []
    base = side_profile("fi_b", [(-0.80, 0.0), (0.72, 0.0), (0.86, 0.14),
                                 (0.60, 0.22), (-0.70, 0.22)],
                        0.72, M.dark_metal("iron_base"))
    bevel(base, 0.03, 2)
    smooth(base, 28)
    parts.append(base)
    post_a = cyl("fi_p1", r=0.055, depth=0.34, loc=(-0.42, 0, 0.38), verts=14)
    post_b = cyl("fi_p2", r=0.055, depth=0.34, loc=(0.42, 0, 0.38), verts=14)
    for p in (post_a, post_b):
        M.assign(p, M.dark_metal("iron_base"))
        parts.append(p)
    handle = side_profile("fi_h", [(-0.52, 0.0), (-0.40, 0.22), (0.40, 0.22), (0.52, 0.0),
                                   (0.34, 0.06), (-0.34, 0.06)],
                          0.18, M.wood("iron_handle", (0.26, 0.14, 0.07, 1)))
    handle.location = (0, 0.09, 0.55)
    smooth(handle, 30)
    parts.append(handle)
    return parts


def toolbox():
    parts = []
    body = cube("tb_b", (1.45, 0.72, 0.56), loc=(0, 0, 0.28))
    bevel(body, 0.03, 2)
    M.assign(body, M.paint("tool_red", (0.56, 0.07, 0.06, 1)))
    parts.append(body)
    lid = cube("tb_l", (1.48, 0.75, 0.10), loc=(0, 0, 0.60))
    bevel(lid, 0.02, 2)
    M.assign(lid, M.paint("tool_red_dark", (0.42, 0.05, 0.05, 1)))
    parts.append(lid)
    handle = torus("tb_h", major=0.34, minor=0.045, loc=(0, 0, 0.66),
                   rot=(0, math.radians(90), 0))
    for v in handle.data.vertices:
        if v.co.z < 0:
            v.co.z *= 0.1
    M.assign(handle, M.dark_metal("tool_handle"))
    parts.append(handle)
    for x in (-0.46, 0.46):
        c = cube(f"tb_c{x}", (0.14, 0.76, 0.16), loc=(x, 0, 0.48))
        M.assign(c, M.steel("tool_clasp"))
        parts.append(c)
    return parts


def tyre():
    t = torus("ty", major=0.72, minor=0.30, loc=(0, 0, 0.30), ms=56, ms2=24)
    M.assign(t, M.dark_metal("rubber"))
    parts = [t]
    for i in range(22):                      # tread blocks
        a = TAU * i / 22
        b = cube(f"ty_t{i}", (0.16, 0.10, 0.56),
                 loc=(1.00 * math.cos(a), 1.00 * math.sin(a), 0.30), rot=(0, 0, a))
        M.assign(b, M.dark_metal("rubber"))
        parts.append(b)
    rim = cyl("ty_r", r=0.46, depth=0.34, loc=(0, 0, 0.30), verts=36)
    smooth(rim, 30)
    M.assign(rim, M.steel("tyre_rim"))
    parts.append(rim)
    return parts


def umbrella():
    parts = []
    canopy = lathe("um_c", [(0.00, 0.72), (0.28, 0.60), (0.62, 0.38), (0.92, 0.12), (0.98, 0.04)],
                   segments=8, close_bottom=False, close_top=False)
    solidify(canopy, 0.03)
    smooth(canopy, 40)
    M.assign(canopy, M.paint("umbrella_navy", (0.10, 0.14, 0.38, 1)))
    parts.append(canopy)
    shaft = cyl("um_s", r=0.035, depth=1.70, loc=(0, 0, 0.42), verts=14)
    M.assign(shaft, M.dark_metal("umbrella_shaft"))
    parts.append(shaft)
    hook = torus("um_h", major=0.15, minor=0.033, loc=(0.13, 0, -0.40),
                 rot=(0, math.radians(90), 0))
    M.assign(hook, M.wood("umbrella_hook", (0.30, 0.17, 0.08, 1)))
    parts.append(hook)
    # one broken rib, bent out of the canopy
    rib = cyl("um_rib", r=0.022, depth=0.92, loc=(0.52, 0.30, 0.46),
              rot=(math.radians(28), math.radians(62), 0), verts=10)
    M.assign(rib, M.dark_metal("umbrella_shaft"))
    parts.append(rib)
    return parts


def filmcamera():
    parts = []
    body = cube("fc_b", (1.30, 0.58, 0.78), loc=(0, 0, 0.39))
    bevel(body, 0.045, 3)
    M.assign(body, M.leather("camera_body", (0.11, 0.10, 0.10, 1)))
    parts.append(body)
    top = cube("fc_t", (1.30, 0.58, 0.16), loc=(0, 0, 0.84))
    bevel(top, 0.03, 2)
    M.assign(top, M.steel("camera_chrome"))
    parts.append(top)
    barrel = lathe("fc_l", [(0.00, 0.00), (0.32, 0.00), (0.32, 0.22), (0.28, 0.26),
                            (0.28, 0.40), (0.24, 0.44), (0.00, 0.44)], segments=40)
    barrel.rotation_euler = (math.radians(-90), 0, 0)
    barrel.location = (0, -0.29, 0.42)
    smooth(barrel, 32)
    M.assign(barrel, M.dark_metal("lens_barrel"))
    parts.append(barrel)
    glass = cyl("fc_g", r=0.23, depth=0.03, loc=(0, -0.72, 0.42),
                rot=(math.radians(90), 0, 0), verts=36)
    M.assign(glass, M.gem("lens_glass", (0.20, 0.34, 0.50, 1)))
    parts.append(glass)
    for x in (-0.44, 0.44):
        k = cyl(f"fc_k{x}", r=0.13, depth=0.14, loc=(x, 0, 0.95), verts=24)
        smooth(k, 30)
        M.assign(k, M.steel("camera_chrome"))
        parts.append(k)
    shutter = cyl("fc_s", r=0.055, depth=0.07, loc=(0.44, -0.12, 1.04), verts=16)
    M.assign(shutter, M.paint("shutter", (0.60, 0.10, 0.08, 1)))
    parts.append(shutter)
    return parts


def guitar():
    parts = []
    # body outline: two bouts with a waist
    pts = []
    n = 60
    for i in range(n + 1):
        a = TAU * i / n
        r = 0.86 + 0.20 * math.cos(2 * a) - 0.08 * math.cos(4 * a)
        pts.append((r * math.cos(a) * 0.86, r * math.sin(a)))
    body = prism("gt_b", pts, height=0.26)
    body.rotation_euler = (math.radians(90), 0, 0)
    body.location = (0, 0.13, 0.92)
    smooth(body, 34)
    bevel(body, 0.035, 2)
    M.assign(body, M.car_paint("guitar_burst", (0.34, 0.12, 0.03, 1)))
    parts.append(body)

    hole = cyl("gt_h", r=0.24, depth=0.30, loc=(0, 0, 1.00),
               rot=(math.radians(90), 0, 0), verts=36)
    M.assign(hole, M.plastic("sound_hole", (0.04, 0.03, 0.03, 1)))
    parts.append(hole)
    rosette = torus("gt_ro", major=0.29, minor=0.022, loc=(0, -0.135, 1.00),
                    rot=(math.radians(90), 0, 0))
    M.assign(rosette, M.gold("gold_rosette"))
    parts.append(rosette)

    neck = cube("gt_n", (0.22, 0.14, 1.45), loc=(0, 0, 2.42))
    bevel(neck, 0.02, 2)
    M.assign(neck, M.wood("neck_wood", (0.24, 0.13, 0.06, 1)))
    parts.append(neck)
    head = cube("gt_hd", (0.30, 0.10, 0.42), loc=(0, 0, 3.32), rot=(math.radians(-9), 0, 0))
    bevel(head, 0.02, 2)
    M.assign(head, M.wood("neck_wood", (0.18, 0.09, 0.04, 1)))
    parts.append(head)
    bridge = cube("gt_br", (0.46, 0.10, 0.09), loc=(0, -0.13, 0.56))
    M.assign(bridge, M.wood("neck_wood", (0.14, 0.08, 0.04, 1)))
    parts.append(bridge)
    for i in range(6):
        x = -0.075 + i * 0.03
        s = cube(f"gt_s{i}", (0.012, 0.012, 2.80), loc=(x, -0.16, 1.95))
        M.assign(s, M.steel("string"))
        parts.append(s)
        peg = cyl(f"gt_p{i}", r=0.035, depth=0.14,
                  loc=(0.17 * (1 if i < 3 else -1), 0, 3.20 + (i % 3) * 0.13),
                  rot=(0, math.radians(90), 0), verts=12)
        M.assign(peg, M.steel("string"))
        parts.append(peg)
    return parts


def leatherbag():
    parts = []
    body = cube("lb_b", (1.20, 0.52, 0.86), loc=(0, 0, 0.43))
    bevel(body, 0.09, 4)
    M.assign(body, M.leather("bag_leather", (0.32, 0.17, 0.07, 1)))
    parts.append(body)
    flap = cube("lb_f", (1.22, 0.54, 0.34), loc=(0, -0.03, 0.78))
    bevel(flap, 0.06, 3)
    M.assign(flap, M.leather("bag_flap", (0.26, 0.13, 0.05, 1)))
    parts.append(flap)
    for x in (-0.34, 0.34):
        s = cube(f"lb_s{x}", (0.11, 0.58, 0.30), loc=(x, -0.02, 0.60))
        M.assign(s, M.leather("bag_strap", (0.20, 0.10, 0.04, 1)))
        parts.append(s)
        b = cube(f"lb_bk{x}", (0.13, 0.05, 0.12), loc=(x, -0.30, 0.50))
        M.assign(b, M.gold_worn())
        parts.append(b)
    handle = torus("lb_h", major=0.26, minor=0.045, loc=(0, 0, 0.98),
                   rot=(0, math.radians(90), 0))
    for v in handle.data.vertices:
        if v.co.z < 0:
            v.co.z *= 0.12
    M.assign(handle, M.leather("bag_strap", (0.20, 0.10, 0.04, 1)))
    parts.append(handle)
    return parts


def wallclock():
    parts = []
    case = lathe("wc_c", [(0.00, 0.00), (0.88, 0.00), (0.92, 0.06), (0.92, 0.26),
                          (0.84, 0.32), (0.00, 0.32)], segments=56)
    smooth(case, 32)
    M.assign(case, M.wood("clock_wood", (0.28, 0.15, 0.07, 1)))
    parts.append(case)
    face = cyl("wc_f", r=0.76, depth=0.02, loc=(0, 0, 0.325), verts=56)
    M.assign(face, M.plastic("clock_face", (0.94, 0.91, 0.84, 1)))
    parts.append(face)
    ring = torus("wc_r", major=0.86, minor=0.05, loc=(0, 0, 0.325))
    M.assign(ring, M.gold_worn())
    parts.append(ring)
    for i in range(12):
        a = TAU * i / 12
        m = cube(f"wc_m{i}", (0.045, 0.13, 0.014),
                 loc=(0.60 * math.cos(a), 0.60 * math.sin(a), 0.336), rot=(0, 0, -a))
        M.assign(m, M.paint("ink", (0.10, 0.08, 0.06, 1)))
        parts.append(m)
    h1 = cube("wc_h1", (0.05, 0.42, 0.016), loc=(0, 0.21, 0.345))
    h2 = cube("wc_h2", (0.038, 0.62, 0.016), loc=(0.22, -0.13, 0.355),
              rot=(0, 0, math.radians(-62)))
    pin = cyl("wc_p", r=0.045, depth=0.03, loc=(0, 0, 0.365), verts=16)
    for o in (h1, h2, pin):
        M.assign(o, M.dark_metal("hand"))
        parts.append(o)
    return parts


# ============================ LOT TYPES ==================================

def garage():
    parts = []
    walls = cube("gr_w", (2.3, 1.7, 1.15), loc=(0, 0, 0.575))
    M.assign(walls, M.plastic("garage_wall", (0.62, 0.62, 0.64, 1)))
    parts.append(walls)
    roof = side_profile("gr_r", [(-1.26, 0.0), (0.0, 0.52), (1.26, 0.0)],
                        1.80, M.paint("garage_roof", (0.32, 0.33, 0.36, 1)))
    roof.location = (0, 0.90, 1.15)
    parts.append(roof)
    door = cube("gr_d", (1.70, 0.06, 0.92), loc=(0, -0.86, 0.46))
    M.assign(door, M.steel("garage_door"))
    parts.append(door)
    for i in range(6):
        sl = cube(f"gr_s{i}", (1.70, 0.03, 0.03), loc=(0, -0.90, 0.10 + i * 0.15))
        M.assign(sl, M.dark_metal("door_slat"))
        parts.append(sl)
    return parts


def warehouse():
    parts = []
    body = cube("wh_b", (3.0, 1.9, 1.30), loc=(0, 0, 0.65))
    M.assign(body, M.paint("warehouse_brick", (0.48, 0.24, 0.17, 1)))
    parts.append(body)
    roof = side_profile("wh_r", [(-1.60, 0.0), (0.0, 0.48), (1.60, 0.0)],
                        2.0, M.dark_metal("warehouse_roof"))
    roof.location = (0, 1.0, 1.30)
    parts.append(roof)
    for x in (-0.92, 0.92):
        w = cube(f"wh_w{x}", (0.58, 0.06, 0.40), loc=(x, -0.96, 0.92))
        M.assign(w, M.emissive("warehouse_glow", (1.0, 0.80, 0.42, 1), 1.6))
        parts.append(w)
    door = cube("wh_d", (1.00, 0.07, 0.86), loc=(0, -0.96, 0.43))
    M.assign(door, M.wood("warehouse_door", (0.26, 0.15, 0.08, 1)))
    parts.append(door)
    return parts


def villa():
    parts = []
    base = cube("vl_b", (2.2, 1.6, 1.00), loc=(0, 0, 0.50))
    bevel(base, 0.02, 2)
    M.assign(base, M.plastic("villa_wall", (0.93, 0.91, 0.86, 1)))
    parts.append(base)
    roof = side_profile("vl_r", [(-1.26, 0.0), (0.0, 0.62), (1.26, 0.0)],
                        1.75, M.paint("villa_tile", (0.42, 0.21, 0.13, 1)))
    roof.location = (0, 0.875, 1.00)
    parts.append(roof)
    door = cube("vl_d", (0.38, 0.06, 0.62), loc=(0, -0.81, 0.31))
    M.assign(door, M.wood("door_wood"))
    parts.append(door)
    for x in (-0.68, 0.68):
        w = cube(f"vl_w{x}", (0.42, 0.06, 0.38), loc=(x, -0.81, 0.62))
        M.assign(w, M.gem("window_glass", (0.22, 0.48, 0.74, 1)))
        parts.append(w)
    for x in (-0.84, 0.84):
        col = cyl(f"vl_c{x}", r=0.09, depth=1.00, loc=(x, -0.92, 0.50), verts=18)
        smooth(col, 30)
        M.assign(col, M.plastic("villa_wall", (0.96, 0.94, 0.90, 1)))
        parts.append(col)
    return parts


# ============================== CITIES ===================================

def _plinth(tint=(0.62, 0.42, 0.22, 1)):
    """Deliberately darker than the landmarks it carries — a pale monument on a
    pale disc disappears at pin size, which is the only size these are seen at."""
    p = lathe("city_plinth", [(0.00, 0.00), (1.18, 0.00), (1.18, 0.13),
                              (1.05, 0.19), (0.00, 0.19)], segments=56)
    smooth(p, 36)
    M.assign(p, M.plastic("city_base", tint))
    return p


def city_riyadh():
    parts = [_plinth()]
    for i, (x, h, w) in enumerate([(-0.44, 1.45, 0.40), (0.12, 2.15, 0.50), (0.66, 1.15, 0.38)]):
        b = cube(f"ry{i}", (w, w, h), loc=(x, 0, 0.16 + h / 2))
        bevel(b, 0.02, 2)
        M.assign(b, M.plastic("city_stone", (0.94, 0.84, 0.60, 1)))
        parts.append(b)
    span = cube("ry_span", (0.66, 0.46, 0.18), loc=(0.12, 0, 2.38))
    M.assign(span, M.steel("city_steel"))
    parts.append(span)
    return parts


def city_jeddah():
    parts = [_plinth()]
    hull = side_profile("jd_hull", [(-0.90, 0.0), (0.90, 0.0), (0.68, 0.30), (-0.70, 0.30)],
                        0.52, M.wood("dhow_wood", (0.34, 0.20, 0.10, 1)))
    hull.location = (0, 0.26, 0.16)
    parts.append(hull)
    mast = cyl("jd_mast", r=0.045, depth=1.55, loc=(-0.05, 0, 1.22), verts=12)
    M.assign(mast, M.wood("dhow_wood", (0.30, 0.17, 0.08, 1)))
    parts.append(mast)
    sail = prism("jd_sail", [(0.0, 0.0), (1.05, 0.12), (0.05, 1.70)], height=0.04)
    sail.rotation_euler = (math.radians(90), 0, 0)
    sail.location = (-0.02, 0.018, 0.52)
    M.assign(sail, M.plastic("sail_cloth", (0.99, 0.97, 0.92, 1)))
    parts.append(sail)
    return parts


def city_kuwait():
    parts = [_plinth()]
    for i, (x, h, r) in enumerate([(-0.42, 1.30, 0.06), (0.22, 1.95, 0.075)]):
        sh = cyl(f"kw_s{i}", r=r, depth=h, loc=(x, 0, 0.16 + h / 2), verts=16)
        M.assign(sh, M.plastic("kw_shaft", (0.93, 0.91, 0.86, 1)))
        parts.append(sh)
        ball = sphere(f"kw_b{i}", r=0.26 if i else 0.20, loc=(x, 0, 0.16 + h * 0.80),
                      seg=26, rings=16)
        M.assign(ball, M.ceramic("kw_dome", (0.10, 0.52, 0.56, 1)))
        parts.append(ball)
    return parts


def city_doha():
    parts = [_plinth()]
    bowl = lathe("dh_bowl", [(0.00, 0.00), (0.86, 0.00), (0.92, 0.26),
                             (0.80, 0.52), (0.60, 0.56), (0.62, 0.20), (0.00, 0.18)],
                 segments=48, close_top=False)
    bowl.location = (0, 0, 0.19)
    bowl.scale = (1.15, 1.15, 1.45)
    smooth(bowl, 36)
    M.assign(bowl, M.ceramic("stadium", (0.86, 0.36, 0.14, 1)))
    parts.append(bowl)
    pitch = cyl("dh_p", r=0.58, depth=0.03, loc=(0, 0, 0.35), verts=40)
    M.assign(pitch, M.paint("pitch", (0.10, 0.52, 0.22, 1)))
    parts.append(pitch)
    return parts


def city_dubai():
    parts = [_plinth()]
    for i in range(7):
        s = 1.0 - i * 0.115
        b = cube(f"db{i}", (0.52 * s, 0.52 * s, 0.34), loc=(0, 0, 0.16 + 0.17 + i * 0.32),
                 rot=(0, 0, math.radians(i * 11)))
        M.assign(b, M.ceramic("db_glass", (0.20, 0.44, 0.66, 1)))
        parts.append(b)
    spire = cone("db_sp", r1=0.05, r2=0.0, depth=0.80, loc=(0, 0, 2.70), verts=14)
    M.assign(spire, M.steel("city_steel"))
    parts.append(spire)
    return parts


def city_cairo():
    parts = [_plinth()]
    for i, (x, y, s) in enumerate([(0.0, 0.0, 1.35), (-0.86, 0.34, 0.80), (0.80, -0.30, 0.58)]):
        p = cone(f"cr_p{i}", r1=0.80 * s, r2=0.0, depth=1.05 * s,
                 loc=(x, y, 0.16 + 0.525 * s), verts=4, rot=(0, 0, math.radians(45)))
        M.assign(p, M.plastic("pyramid_stone", (0.56, 0.34, 0.10, 1)))
        parts.append(p)
    return parts


def city_beirut():
    parts = [_plinth()]
    trunk = cyl("br_t", r=0.09, depth=0.70, loc=(0, 0, 0.16 + 0.35), verts=16)
    M.assign(trunk, M.wood("cedar_trunk", (0.30, 0.18, 0.09, 1)))
    parts.append(trunk)
    for i, (z, r) in enumerate([(1.05, 1.00), (1.52, 0.78), (1.95, 0.50)]):
        tier = cone(f"br_c{i}", r1=r, r2=r * 0.25, depth=0.34, loc=(0, 0, z), verts=28)
        smooth(tier, 36)
        M.assign(tier, M.paint("cedar_green", (0.10, 0.34, 0.20, 1)))
        parts.append(tier)
    return parts


def city_casablanca():
    parts = [_plinth()]
    base = cube("cb_b", (1.30, 1.00, 0.70), loc=(0, 0, 0.16 + 0.35))
    M.assign(base, M.plastic("mosque_wall", (0.94, 0.92, 0.88, 1)))
    parts.append(base)
    tower = cube("cb_t", (0.46, 0.46, 2.15), loc=(0.42, 0, 0.19 + 1.075))
    M.assign(tower, M.plastic("mosque_wall", (0.95, 0.93, 0.89, 1)))
    parts.append(tower)
    cap = lathe("cb_cap", [(0.00, 0.00), (0.30, 0.00), (0.24, 0.16), (0.10, 0.30), (0.00, 0.34)],
                segments=28)
    cap.location = (0.42, 0, 2.34)
    smooth(cap, 34)
    M.assign(cap, M.paint("mosque_green", (0.09, 0.36, 0.22, 1)))
    parts.append(cap)
    dome = lathe("cb_d", [(0.00, 0.00), (0.34, 0.00), (0.30, 0.18), (0.16, 0.34), (0.00, 0.38)],
                 segments=32)
    dome.location = (-0.34, 0, 0.86)
    smooth(dome, 34)
    M.assign(dome, M.paint("mosque_green", (0.09, 0.36, 0.22, 1)))
    parts.append(dome)
    arch = cube("cb_a", (0.32, 0.06, 0.44), loc=(-0.30, -0.51, 0.16 + 0.22))
    M.assign(arch, M.wood("door_wood"))
    parts.append(arch)
    return parts


# ============================ CHARACTERS =================================

def _bust(skin, robe, head_fn=None, hair=None):
    parts = []
    torso = lathe("ch_t", [(0.00, 0.00), (0.72, 0.00), (0.66, 0.26), (0.52, 0.62),
                           (0.34, 0.86), (0.26, 0.96), (0.00, 0.98)], segments=44)
    smooth(torso, 36)
    M.assign(torso, robe)
    parts.append(torso)

    neck = cyl("ch_n", r=0.17, depth=0.22, loc=(0, 0, 1.02), verts=22)
    smooth(neck, 30)
    M.assign(neck, skin)
    parts.append(neck)

    head = sphere("ch_h", r=0.40, loc=(0, 0, 1.42), seg=36, rings=22)
    head.scale = (0.92, 0.88, 1.06)
    M.assign(head, skin)
    parts.append(head)

    for sgn in (1, -1):
        e = sphere(f"ch_e{sgn}", r=0.055, loc=(sgn * 0.15, -0.33, 1.47), seg=16, rings=10)
        M.assign(e, M.plastic("eye", (0.06, 0.05, 0.05, 1)))
        parts.append(e)
        br = cube(f"ch_br{sgn}", (0.15, 0.04, 0.035), loc=(sgn * 0.15, -0.34, 1.60),
                  rot=(0, math.radians(sgn * -7), 0))
        M.assign(br, M.plastic("brow", (0.10, 0.07, 0.05, 1)))
        parts.append(br)
    nose = sphere("ch_no", r=0.065, loc=(0, -0.38, 1.40), seg=14, rings=10)
    M.assign(nose, skin)
    parts.append(nose)
    mouth = cube("ch_m", (0.15, 0.03, 0.028), loc=(0, -0.36, 1.26))
    M.assign(mouth, M.plastic("mouth", (0.45, 0.22, 0.18, 1)))
    parts.append(mouth)

    if hair:
        parts += hair()
    if head_fn:
        parts += head_fn()
    return parts


def char_ghutra():
    skin = M.plastic("skin_a", (0.86, 0.68, 0.48, 1))
    robe = M.plastic("thobe_white", (0.95, 0.94, 0.91, 1))

    def head():
        out = []
        cloth = sphere("gh_c", r=0.46, loc=(0, 0, 1.46), seg=36, rings=22)
        cloth.scale = (1.0, 0.98, 1.02)
        for v in cloth.data.vertices:
            if v.co.z < -0.05:
                v.co.z *= 0.30
        smooth(cloth, 40)
        M.assign(cloth, M.plastic("ghutra_white", (0.97, 0.96, 0.94, 1)))
        out.append(cloth)
        for sgn in (1, -1):
            fall = cube(f"gh_f{sgn}", (0.30, 0.34, 0.76), loc=(sgn * 0.40, 0.06, 1.12),
                        rot=(0, math.radians(sgn * 6), 0))
            bevel(fall, 0.07, 3)
            M.assign(fall, M.plastic("ghutra_white", (0.96, 0.95, 0.93, 1)))
            out.append(fall)
        for z in (1.70, 1.62):
            cord = torus("gh_a", major=0.40, minor=0.038, loc=(0, 0, z))
            M.assign(cord, M.plastic("agal_black", (0.05, 0.05, 0.06, 1)))
            out.append(cord)
        return out

    return _bust(skin, robe, head_fn=head)


def char_hijab():
    skin = M.plastic("skin_b", (0.84, 0.64, 0.46, 1))
    robe = M.plastic("abaya_plum", (0.30, 0.12, 0.34, 1))

    def head():
        out = []
        scarf = sphere("hj_s", r=0.47, loc=(0, 0.02, 1.45), seg=36, rings=22)
        scarf.scale = (1.0, 1.02, 1.05)
        for v in scarf.data.vertices:
            if v.co.y < -0.18 and v.co.z > -0.10:
                v.co.y *= 0.62
        smooth(scarf, 40)
        M.assign(scarf, M.plastic("hijab_plum", (0.44, 0.18, 0.48, 1)))
        out.append(scarf)
        drape = lathe("hj_d", [(0.00, 0.00), (0.52, 0.10), (0.56, 0.42), (0.40, 0.72), (0.00, 0.80)],
                      segments=36, close_top=False)
        drape.location = (0, 0.04, 0.84)
        smooth(drape, 38)
        M.assign(drape, M.plastic("hijab_plum", (0.40, 0.16, 0.44, 1)))
        out.append(drape)
        return out

    return _bust(skin, robe, head_fn=head)


def char_cap():
    skin = M.plastic("skin_c", (0.58, 0.38, 0.22, 1))
    robe = M.plastic("shirt_blue", (0.12, 0.34, 0.68, 1))

    def hair():
        h = sphere("cp_hair", r=0.41, loc=(0, 0, 1.48), seg=30, rings=18)
        for v in h.data.vertices:
            if v.co.z < 0:
                v.co.z *= 0.2
        smooth(h, 40)
        M.assign(h, M.plastic("hair_dark", (0.07, 0.05, 0.04, 1)))
        return [h]

    def head():
        out = []
        crown = sphere("cp_c", r=0.42, loc=(0, 0, 1.56), seg=30, rings=18)
        for v in crown.data.vertices:
            if v.co.z < 0:
                v.co.z *= 0.12
        smooth(crown, 40)
        M.assign(crown, M.paint("cap_red", (0.62, 0.10, 0.08, 1)))
        out.append(crown)
        peak = cube("cp_p", (0.56, 0.42, 0.055), loc=(0, -0.42, 1.56), rot=(math.radians(-9), 0, 0))
        bevel(peak, 0.05, 3)
        M.assign(peak, M.paint("cap_red_dark", (0.46, 0.07, 0.06, 1)))
        out.append(peak)
        return out

    return _bust(skin, robe, head_fn=head, hair=hair)


def char_suit():
    skin = M.plastic("skin_d", (0.90, 0.75, 0.60, 1))
    robe = M.plastic("suit_navy", (0.08, 0.10, 0.20, 1))

    def hair():
        h = sphere("st_hair", r=0.41, loc=(0, 0.02, 1.50), seg=30, rings=18)
        for v in h.data.vertices:
            if v.co.z < -0.02:
                v.co.z *= 0.18
        smooth(h, 40)
        M.assign(h, M.plastic("hair_grey", (0.62, 0.62, 0.62, 1)))
        return [h]

    def head():
        out = []
        shirt = lathe("st_sh", [(0.00, 0.00), (0.30, 0.00), (0.26, 0.26), (0.00, 0.30)],
                      segments=28)
        shirt.location = (0, -0.10, 0.70)
        M.assign(shirt, M.plastic("shirt_white", (0.96, 0.96, 0.95, 1)))
        out.append(shirt)
        tie = cube("st_tie", (0.13, 0.10, 0.44), loc=(0, -0.32, 0.72))
        M.assign(tie, M.paint("tie_red", (0.52, 0.06, 0.12, 1)))
        out.append(tie)
        return out

    return _bust(skin, robe, head_fn=head, hair=hair)


def char_player():
    skin = M.plastic("skin_e", (0.88, 0.70, 0.52, 1))
    robe = M.plastic("thobe_green", (0.10, 0.44, 0.28, 1))

    def head():
        out = []
        cloth = sphere("pl_c", r=0.46, loc=(0, 0, 1.46), seg=36, rings=22)
        for v in cloth.data.vertices:
            if v.co.z < -0.05:
                v.co.z *= 0.30
        smooth(cloth, 40)
        M.assign(cloth, M.plastic("ghutra_red", (0.80, 0.26, 0.20, 1)))
        out.append(cloth)
        for sgn in (1, -1):
            fall = cube(f"pl_f{sgn}", (0.30, 0.34, 0.76), loc=(sgn * 0.40, 0.06, 1.12),
                        rot=(0, math.radians(sgn * 6), 0))
            bevel(fall, 0.07, 3)
            M.assign(fall, M.plastic("ghutra_red", (0.78, 0.24, 0.19, 1)))
            out.append(fall)
        for z in (1.70, 1.62):
            cord = torus("pl_a", major=0.40, minor=0.038, loc=(0, 0, z))
            M.assign(cord, M.plastic("agal_black", (0.05, 0.05, 0.06, 1)))
            out.append(cord)
        return out

    return _bust(skin, robe, head_fn=head)


BUILDERS3 = {
    "ruby": ruby, "blackpearl": blackpearl, "treasuremap": treasuremap,
    "magiclamp": magiclamp, "meteorite": meteorite,
    "typewriter": typewriter, "flatiron": flatiron, "toolbox": toolbox,
    "tyre": tyre, "umbrella": umbrella, "filmcamera": filmcamera,
    "guitar": guitar, "leatherbag": leatherbag, "wallclock": wallclock,
    "garage": garage, "warehouse": warehouse, "villa": villa,
    "city_riyadh": city_riyadh, "city_jeddah": city_jeddah, "city_kuwait": city_kuwait,
    "city_doha": city_doha, "city_dubai": city_dubai, "city_cairo": city_cairo,
    "city_beirut": city_beirut, "city_casablanca": city_casablanca,
    "char_ghutra": char_ghutra, "char_hijab": char_hijab, "char_cap": char_cap,
    "char_suit": char_suit, "char_player": char_player,
}
