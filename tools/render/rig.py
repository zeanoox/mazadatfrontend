"""Studio rig for مزادات item renders.

Every object in the catalogue is shot through the SAME camera, lights and
film settings, so 51 separate renders read as one photographed set. That
consistency is the whole point — it is what makes pre-rendered art look
deliberate rather than clip-art.

  - 85 mm lens, 3/4 view, slight top-down: product-shot framing with
    almost no perspective distortion.
  - Three-point rig: warm key upper-left (matching the vector set's light
    direction), cool rim behind, broad fill.
  - Shadow-catcher floor on transparent film, so each PNG drops onto any
    card colour and still carries a real soft contact shadow.
"""
import math
import bpy
from mathutils import Vector

RES = 512
SAMPLES = 48


def _clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _world():
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.26, 0.30, 0.38, 1)
    bg.inputs[1].default_value = 0.55


def _area(name, loc, rot, size, energy, color):
    d = bpy.data.lights.new(name, type="AREA")
    d.shape = "RECTANGLE"
    d.size, d.size_y = size
    d.energy = energy
    d.color = color
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.collection.objects.link(o)
    return o


def _track(obj, target=Vector((0, 0, 0.35))):
    direction = target - Vector(obj.location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


CAMERAS = {
    "product": {"loc": (3.1, -3.6, 2.5), "lens": 85},   # 3/4 from above
    "bust":    {"loc": (1.5, -4.2, 1.9), "lens": 95},   # lower, more frontal
    "hero":    {"loc": (3.4, -3.9, 1.7), "lens": 90},   # low, for vehicles
}


def setup(camera="product"):
    """Build the studio. Call once per render process."""
    _clear()
    scene = bpy.context.scene
    _world()

    # ---- camera: 3/4, slightly above ----
    preset = CAMERAS.get(camera, CAMERAS["product"])
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = preset["lens"]
    cam = bpy.data.objects.new("cam", cam_d)
    cam.location = preset["loc"]
    bpy.context.collection.objects.link(cam)
    _track(cam)
    scene.camera = cam

    # ---- key / rim / fill ----
    k = _area("key", (-2.6, -2.2, 3.4), (0, 0, 0), (3.5, 3.5), 420, (1.0, 0.93, 0.82))
    _track(k)
    r = _area("rim", (2.4, 2.9, 2.2), (0, 0, 0), (2.6, 2.6), 300, (0.72, 0.84, 1.0))
    _track(r)
    f = _area("fill", (3.0, -1.6, 1.1), (0, 0, 0), (4.0, 4.0), 90, (1.0, 0.97, 0.95))
    _track(f)

    # Overhead softbox. Without it, any flat horizontal metal face mirrors
    # the empty world and renders near-black — a coin's face reads as a hole.
    # Curved metal never shows this, so it's easy to miss until something flat
    # appears in the catalogue.
    box = _area("softbox", (0, 0, 5.0), (0, 0, 0), (8.0, 8.0), 130, (1.0, 0.97, 0.92))
    box.rotation_euler = (0, 0, 0)

    # ---- shadow catcher ----
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "floor"
    floor.is_shadow_catcher = True

    # ---- film / engine ----
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 16
    scene.render.film_transparent = True
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    return scene


def frame_object(objs, margin=1.22):
    """Fit the camera to the subject so every item fills the frame equally —
    a coin and a palace end up the same visual size on the card."""
    pts = []
    for o in objs:
        if o.type != "MESH":
            continue
        for c in o.bound_box:
            pts.append(o.matrix_world @ Vector(c))
    if not pts:
        return
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) / 2
    radius = max((p - centre).length for p in pts) * margin

    cam = bpy.context.scene.camera
    direction = (Vector(cam.location) - Vector((0, 0, 0))).normalized()
    fov = cam.data.angle
    dist = radius / math.sin(fov / 2)
    cam.location = centre + direction * dist
    _track(cam, centre)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
