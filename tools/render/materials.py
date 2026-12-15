"""PBR materials for the مزادات catalogue.

Rarity is carried by the UI, not the material — so a 'legendary' sports car
and a 'common' one use the same paint shader. What changes per item is the
real-world substance: gold, steel, gem, ceramic, wood, leather, paint.
"""
import bpy


def _mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes["Principled BSDF"]


def _set(b, **kw):
    alias = {
        "base": "Base Color", "metallic": "Metallic", "rough": "Roughness",
        "ior": "IOR", "transmission": "Transmission Weight",
        "coat": "Coat Weight", "coat_rough": "Coat Roughness",
        "spec": "Specular IOR Level", "emission": "Emission Color",
        "emission_strength": "Emission Strength", "anisotropic": "Anisotropic",
        "sheen": "Sheen Weight",
    }
    for k, v in kw.items():
        key = alias.get(k, k)
        if key in b.inputs:
            b.inputs[key].default_value = v


def gold(name="gold", tint=(1.0, 0.68, 0.16, 1)):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=1.0, rough=0.18)
    return m


def gold_worn(name="gold_worn"):
    m, b = _mat(name)
    if b:
        _set(b, base=(0.78, 0.52, 0.13, 1), metallic=1.0, rough=0.40)
    return m


def steel(name="steel"):
    m, b = _mat(name)
    if b:
        _set(b, base=(0.82, 0.85, 0.88, 1), metallic=1.0, rough=0.16)
    return m


def dark_metal(name="dark_metal"):
    m, b = _mat(name)
    if b:
        _set(b, base=(0.12, 0.13, 0.15, 1), metallic=1.0, rough=0.42)
    return m


def gem(name="gem", tint=(0.85, 0.95, 1.0, 1)):
    """Brilliant-cut stone: high IOR, full transmission, razor-sharp."""
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.02, ior=2.42, transmission=1.0)
        m.use_screen_refraction = True
    return m


def glass(name="glass"):
    m, b = _mat(name)
    if b:
        _set(b, base=(0.92, 0.96, 1.0, 1), rough=0.03, ior=1.45, transmission=1.0)
    return m


def car_paint(name="car_paint", tint=(0.62, 0.05, 0.04, 1)):
    """Metallic flake under a clear coat — the thing that makes a car read as a car."""
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.75, rough=0.22, coat=1.0, coat_rough=0.04)
    return m


def ceramic(name="ceramic", tint=(0.13, 0.55, 0.46, 1)):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.12, coat=0.7, coat_rough=0.08)
    return m


def wood(name="wood", tint=(0.33, 0.17, 0.07, 1)):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.52, spec=0.3)
    return m


def leather(name="leather", tint=(0.28, 0.14, 0.06, 1)):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.68, sheen=0.3)
    return m


def plastic(name="plastic", tint=(0.9, 0.9, 0.9, 1)):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.35)
    return m


def paint(name, tint):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, metallic=0.0, rough=0.45)
    return m


def emissive(name="glow", tint=(1.0, 0.82, 0.35, 1), strength=6.0):
    m, b = _mat(name)
    if b:
        _set(b, base=tint, emission=tint, emission_strength=strength)
    return m


def assign(obj, mat, slot=None):
    if slot is None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    else:
        while len(obj.data.materials) <= slot:
            obj.data.materials.append(None)
        obj.data.materials[slot] = mat
    return obj
