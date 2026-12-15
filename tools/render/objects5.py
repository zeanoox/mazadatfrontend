"""City buildings for the My City map.

These are drawn with the orthographic "iso" camera so they line up on the
isometric grid in the app. Unlike the auction items there is no plinth: the
land tile the app draws underneath is the ground, so each building sits flat
on z=0 and is sized to roughly fill one tile (about 2.0 across).
"""
import math

import materials as M
from objects import cube, cyl, sphere, cone, torus, prism, smooth, bevel

# Shared palette so the eight buildings read as one town.
# Saturated, so the buildings read at tile size against green and grey.
SAND = (0.86, 0.64, 0.33, 1)
SAND_D = (0.68, 0.45, 0.21, 1)
WHITE = (0.90, 0.86, 0.78, 1)
TEAL = (0.10, 0.52, 0.56, 1)
ROOF_R = (0.62, 0.15, 0.12, 1)
ROOF_B = (0.13, 0.22, 0.46, 1)
TRIM = (0.30, 0.17, 0.09, 1)


def _ground(name, r=1.0, tint=(0.38, 0.62, 0.20, 1), h=0.10):
    """A low pad so the building reads as standing on its own parcel."""
    g = cube(name, (r * 2, r * 2, h), loc=(0, 0, h / 2))
    bevel(g, width=0.03, segments=2)
    M.assign(g, M.plastic(f"{name}_m", tint))
    return g


def _window(name, w=0.22, h=0.30, loc=(0, 0, 0), rot=(0, 0, 0), tint=TEAL):
    p = cube(name, (w, 0.05, h), loc=loc, rot=rot)
    M.assign(p, M.paint(f"{name}_m", tint))
    return p


def _windows_row(prefix, n, y, z, span=1.0, **kw):
    out = []
    if n == 1:
        xs = [0.0]
    else:
        xs = [-span / 2 + i * (span / (n - 1)) for i in range(n)]
    for i, x in enumerate(xs):
        out.append(_window(f"{prefix}{i}", loc=(x, y, z), **kw))
    return out


def _door(name, loc, w=0.34, h=0.46):
    d = cube(name, (w, 0.06, h), loc=loc)
    M.assign(d, M.wood(f"{name}_m"))
    return d


def _sign(name, tint, loc, w=0.9, h=0.22):
    s = cube(name, (w, 0.08, h), loc=loc)
    bevel(s, width=0.02, segments=2)
    M.assign(s, M.paint(f"{name}_m", tint))
    return s


def _flat_roof(name, sx, sy, z, tint=SAND_D, lip=0.06):
    r = cube(name, (sx, sy, 0.10), loc=(0, 0, z))
    bevel(r, width=0.02, segments=2)
    M.assign(r, M.plastic(f"{name}_m", tint))
    out = [r]
    # parapet so the roofline reads from above
    for i, (ox, oy, w, d) in enumerate([
        (0, sy / 2 - lip / 2, sx, lip), (0, -sy / 2 + lip / 2, sx, lip),
        (sx / 2 - lip / 2, 0, lip, sy), (-sx / 2 + lip / 2, 0, lip, sy),
    ]):
        p = cube(f"{name}_p{i}", (w, d, 0.14), loc=(ox, oy, z + 0.10))
        M.assign(p, M.plastic(f"{name}_pm", tint))
        out.append(p)
    return out


def _pitched_roof(name, sx, sy, z, height=0.45, tint=ROOF_R):
    """Gabled roof as a prism, ridge running along X."""
    pts = [(-sy / 2 - 0.10, 0.0), (sy / 2 + 0.10, 0.0), (0.0, height)]
    r = prism(name, pts, sx, z=0)
    # prism extrudes along Z, so stand it up and point the ridge along X
    r.rotation_euler = (0, math.radians(90), 0)
    r.location = (sx / 2, 0, z)
    M.assign(r, M.plastic(f"{name}_m", tint))
    return r


# ---------------------------------------------------------------- venues


def bld_land():
    """Bought but empty parcel: fenced yard with a display pad."""
    parts = [_ground("ld_g", tint=(0.40, 0.64, 0.22, 1))]
    pad = cyl("ld_pad", r=0.46, depth=0.10, loc=(0, 0, 0.15))
    M.assign(pad, M.ceramic("ld_pad_m", (0.78, 0.62, 0.38, 1)))
    parts.append(pad)
    for i, (x, y) in enumerate([(-0.86, 0), (0.86, 0), (0, -0.86), (0, 0.86)]):
        post = cube(f"ld_p{i}", (0.10, 0.10, 0.42), loc=(x, y, 0.31))
        M.assign(post, M.wood("ld_post"))
        parts.append(post)
    for i in range(4):
        a = i * math.pi / 2
        rail = cube(f"ld_r{i}", (1.74, 0.06, 0.08), loc=(0, 0, 0.44), rot=(0, 0, a))
        rail.location = (math.sin(a) * 0.86, -math.cos(a) * 0.86, 0.44)
        M.assign(rail, M.wood("ld_post"))
        parts.append(rail)
    return parts


def bld_jewelry():
    """Small jeweller with a gold sign and a lit glass front."""
    parts = [_ground("jw_g")]
    body = cube("jw_b", (1.5, 1.2, 0.85), loc=(0, 0, 0.10 + 0.425))
    bevel(body, width=0.03, segments=2)
    M.assign(body, M.plastic("jw_wall", (0.93, 0.88, 0.76, 1)))
    parts.append(body)
    glass = cube("jw_glass", (1.18, 0.07, 0.52), loc=(0, -0.60, 0.10 + 0.40))
    M.assign(glass, M.paint("jw_glass_m", (0.16, 0.58, 0.70, 1)))
    parts.append(glass)
    parts.append(_sign("jw_sign", (0.85, 0.52, 0.06, 1), (0, -0.62, 0.10 + 0.78), w=1.2))
    parts += _flat_roof("jw_roof", 1.56, 1.26, 0.10 + 0.88, tint=SAND_D)
    # oversized ring on the roof, so the trade reads at tile size
    ring = torus("jw_ring", major=0.26, minor=0.055, loc=(0, 0, 0.10 + 1.32),
                 rot=(math.radians(90), 0, 0))
    smooth(ring)
    M.assign(ring, M.gold("jw_gold"))
    parts.append(ring)
    gem = sphere("jw_gem", r=0.10, loc=(0, 0, 0.10 + 1.60))
    smooth(gem)
    M.assign(gem, M.gem("jw_gem_m", (0.40, 0.85, 0.95, 1)))
    parts.append(gem)
    return parts


def bld_showroom():
    """Car showroom: wide glass box with a flat canopy."""
    parts = [_ground("sh_g")]
    base = cube("sh_b", (1.7, 1.3, 0.14), loc=(0, 0, 0.10 + 0.07))
    M.assign(base, M.plastic("sh_base", (0.30, 0.32, 0.36, 1)))
    parts.append(base)
    glass = cube("sh_glass", (1.56, 1.16, 0.74), loc=(0, 0, 0.10 + 0.14 + 0.37))
    M.assign(glass, M.paint("sh_glass_m", (0.18, 0.56, 0.72, 1)))
    parts.append(glass)
    for i, x in enumerate((-0.76, -0.25, 0.25, 0.76)):
        m = cube(f"sh_m{i}", (0.07, 1.20, 0.76), loc=(x, 0, 0.10 + 0.14 + 0.38))
        M.assign(m, M.plastic("sh_mull", (0.88, 0.86, 0.82, 1)))
        parts.append(m)
    parts += _flat_roof("sh_roof", 1.84, 1.42, 0.10 + 0.90, tint=(0.56, 0.58, 0.62, 1))
    parts.append(_sign("sh_sign", (0.11, 0.30, 0.62, 1), (0, -0.74, 0.10 + 1.16), w=1.1))
    return parts


def bld_gallery():
    """Art gallery: white cube with a raised skylight lantern."""
    parts = [_ground("gl_g")]
    body = cube("gl_b", (1.5, 1.4, 0.92), loc=(0, 0, 0.10 + 0.46))
    bevel(body, width=0.03, segments=2)
    M.assign(body, M.plastic("gl_wall", (0.90, 0.87, 0.82, 1)))
    parts.append(body)
    parts += _flat_roof("gl_roof", 1.58, 1.48, 0.10 + 0.94, tint=(0.46, 0.44, 0.48, 1))
    lantern = cube("gl_lan", (0.70, 0.64, 0.26), loc=(0, 0, 0.10 + 1.18))
    M.assign(lantern, M.paint("gl_lan_m", (0.22, 0.62, 0.76, 1)))
    parts.append(lantern)
    cap = cube("gl_cap", (0.78, 0.72, 0.07), loc=(0, 0, 0.10 + 1.34))
    M.assign(cap, M.plastic("gl_cap_m", (0.46, 0.44, 0.48, 1)))
    parts.append(cap)
    parts.append(_door("gl_d", (0, -0.71, 0.10 + 0.23)))
    # framed canvas either side of the door
    for i, x in enumerate((-0.48, 0.48)):
        f = cube(f"gl_f{i}", (0.34, 0.05, 0.34), loc=(x, -0.72, 0.10 + 0.56))
        M.assign(f, M.paint(f"gl_f{i}_m", (0.78, 0.24, 0.16, 1) if i else (0.14, 0.38, 0.72, 1)))
        parts.append(f)
    return parts


def bld_museum():
    """Antiquities museum: columned portico under a dome."""
    parts = [_ground("ms_g")]
    steps = cube("ms_st", (1.6, 1.4, 0.16), loc=(0, 0, 0.10 + 0.08))
    M.assign(steps, M.ceramic("ms_stone", (0.82, 0.68, 0.44, 1)))
    parts.append(steps)
    body = cube("ms_b", (1.32, 1.12, 0.78), loc=(0, 0, 0.10 + 0.16 + 0.39))
    M.assign(body, M.ceramic("ms_wall", (0.88, 0.78, 0.60, 1)))
    parts.append(body)
    for i, x in enumerate((-0.52, -0.17, 0.17, 0.52)):
        c = cyl(f"ms_c{i}", r=0.085, depth=0.66, loc=(x, -0.62, 0.10 + 0.16 + 0.33), verts=16)
        smooth(c)
        M.assign(c, M.ceramic("ms_col", (0.92, 0.88, 0.80, 1)))
        parts.append(c)
    arch = cube("ms_arch", (1.34, 0.22, 0.14), loc=(0, -0.62, 0.10 + 0.16 + 0.73))
    M.assign(arch, M.ceramic("ms_wall2", (0.80, 0.68, 0.48, 1)))
    parts.append(arch)
    ped = cyl("ms_ped", r=0.44, depth=0.12, loc=(0, 0, 0.10 + 0.16 + 0.84), verts=24)
    M.assign(ped, M.ceramic("ms_wall2", (0.80, 0.68, 0.48, 1)))
    parts.append(ped)
    dome = sphere("ms_dome", r=0.40, loc=(0, 0, 0.10 + 0.16 + 0.90))
    dome.scale = (1, 1, 0.78)
    smooth(dome)
    M.assign(dome, M.paint("ms_dome_m", (0.08, 0.46, 0.52, 1)))
    parts.append(dome)
    fin = cone("ms_fin", r1=0.05, r2=0.0, depth=0.20, loc=(0, 0, 0.10 + 0.16 + 1.26), verts=12)
    M.assign(fin, M.gold("ms_gold"))
    parts.append(fin)
    return parts


def bld_watchvault():
    """Watch vault: narrow tower with a clock face."""
    parts = [_ground("wv_g")]
    body = cube("wv_b", (1.05, 1.05, 1.55), loc=(0, 0, 0.10 + 0.775))
    bevel(body, width=0.03, segments=2)
    M.assign(body, M.plastic("wv_wall", (0.20, 0.26, 0.40, 1)))
    parts.append(body)
    for i, z in enumerate((0.42, 0.78)):
        parts += _windows_row(f"wv_w{i}_", 2, -0.54, 0.10 + z, span=0.52,
                              w=0.18, h=0.22, tint=(0.92, 0.70, 0.14, 1))
    face = cyl("wv_face", r=0.34, depth=0.07, loc=(0, -0.55, 0.10 + 1.20),
               rot=(math.radians(90), 0, 0), verts=32)
    smooth(face)
    M.assign(face, M.ceramic("wv_face_m", (0.94, 0.91, 0.84, 1)))
    parts.append(face)
    rim = torus("wv_rim", major=0.34, minor=0.035, loc=(0, -0.55, 0.10 + 1.20),
                rot=(math.radians(90), 0, 0))
    smooth(rim)
    M.assign(rim, M.gold("wv_gold"))
    parts.append(rim)
    for n, (ln, ang) in enumerate(((0.22, 1.15), (0.15, 2.6))):
        h = cube(f"wv_h{n}", (0.035, 0.05, ln), loc=(0, -0.60, 0.10 + 1.20))
        h.rotation_euler = (0, 0, 0)
        h.location = (math.sin(ang) * ln / 2, -0.60, 0.10 + 1.20 + math.cos(ang) * ln / 2)
        h.rotation_euler = (0, -ang, 0)
        M.assign(h, M.dark_metal("wv_hand"))
        parts.append(h)
    parts += _flat_roof("wv_roof", 1.16, 1.16, 0.10 + 1.55, tint=(0.12, 0.16, 0.28, 1))
    return parts


def bld_treasury():
    """Treasury: squat stone vault with a round gold door."""
    parts = [_ground("tr_g")]
    body = cube("tr_b", (1.5, 1.25, 0.92), loc=(0, 0, 0.10 + 0.46))
    bevel(body, width=0.04, segments=3)
    M.assign(body, M.ceramic("tr_wall", (0.44, 0.40, 0.36, 1)))
    parts.append(body)
    door = cyl("tr_door", r=0.36, depth=0.10, loc=(0, -0.64, 0.10 + 0.42),
               rot=(math.radians(90), 0, 0), verts=32)
    smooth(door)
    M.assign(door, M.gold_worn("tr_gold"))
    parts.append(door)
    hub = cyl("tr_hub", r=0.10, depth=0.12, loc=(0, -0.70, 0.10 + 0.42),
              rot=(math.radians(90), 0, 0), verts=20)
    smooth(hub)
    M.assign(hub, M.steel("tr_steel"))
    parts.append(hub)
    for i in range(4):
        a = i * math.pi / 4 + math.pi / 8
        sp = cube(f"tr_s{i}", (0.05, 0.05, 0.58), loc=(0, -0.70, 0.10 + 0.42), rot=(0, a, 0))
        M.assign(sp, M.steel("tr_steel"))
        parts.append(sp)
    parts += _flat_roof("tr_roof", 1.58, 1.33, 0.10 + 0.94, tint=(0.30, 0.27, 0.24, 1))
    for i, x in enumerate((-0.52, 0.52)):
        c = cube(f"tr_c{i}", (0.22, 0.22, 0.30), loc=(x, 0, 0.10 + 1.14))
        M.assign(c, M.gold("tr_gold2"))
        parts.append(c)
    return parts


def bld_realty():
    """Realty office: three-storey block with a glass corner."""
    parts = [_ground("rl_g")]
    body = cube("rl_b", (1.35, 1.2, 1.40), loc=(0, 0, 0.10 + 0.70))
    bevel(body, width=0.03, segments=2)
    M.assign(body, M.plastic("rl_wall", (0.76, 0.56, 0.34, 1)))
    parts.append(body)
    corner = cube("rl_cor", (0.42, 0.42, 1.34), loc=(0.52, -0.42, 0.10 + 0.70),
                  rot=(0, 0, math.radians(45)))
    M.assign(corner, M.paint("rl_glass", (0.16, 0.54, 0.70, 1)))
    parts.append(corner)
    for fl, z in enumerate((0.42, 0.80, 1.18)):
        parts += _windows_row(f"rl_w{fl}_", 3, -0.62, 0.10 + z, span=0.78,
                              w=0.19, h=0.24, tint=(0.20, 0.58, 0.74, 1))
    parts.append(_door("rl_d", (-0.42, -0.62, 0.10 + 0.23)))
    parts += _flat_roof("rl_roof", 1.43, 1.28, 0.10 + 1.40, tint=(0.46, 0.32, 0.18, 1))
    parts.append(_sign("rl_sign", (0.10, 0.40, 0.24, 1), (0, -0.64, 0.10 + 1.60), w=1.0))
    return parts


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
