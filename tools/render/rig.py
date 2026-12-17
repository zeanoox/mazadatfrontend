"""Studio rig for مزادات item renders.

Every object in the catalogue is shot through the SAME camera, lights and
film settings, so 51 separate renders read as one photographed set. That
consistency is the whole point — it is what makes pre-rendered art look
deliberate rather than clip-art.

  - 85 mm lens, 3/4 view, slight top-down: product-shot framing with
    almost no perspective distortion.
  - Three-point rig: warm key upper-left (matching the vector set's light
    direction), cool rim behind, broad fill.
  - NO shadow catcher. The baked contact shadow read as a grey smudge on the
    card backgrounds, so the film is fully transparent and the art sits clean.
  - Freestyle ink outlines in the UI's own #2b1a0e, so the renders share the
    game's line language instead of fighting it.
  - Standard view transform, not Filmic: Filmic rolls highlights off toward
    white and desaturates, which is right for photoreal and wrong for a
    cartoon. Standard keeps the colour punchy and flat.
"""
import math
import bpy
from mathutils import Vector

RES = 640
SAMPLES = 48
REAL_SAMPLES = 64
INK = (0.055, 0.028, 0.012)   # #2b1a0e in linear-ish terms
LINE_PX = 2.4


def _clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _world(real=False):
    w = bpy.data.worlds.new("studio")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    if not real:
        bg.inputs[0].default_value = (0.26, 0.30, 0.38, 1)
        bg.inputs[1].default_value = 0.55
        return
    # Realistic items need something in the world to reflect. A flat colour
    # gives metal and glass nothing to pick up, which is most of what makes a
    # render read as plastic; this is a soft studio gradient — bright above,
    # warm bounce below, with a brighter band near the horizon.
    nt = w.node_tree
    tex = nt.nodes.new("ShaderNodeTexGradient")
    tex.gradient_type = "EASING"
    mapn = nt.nodes.new("ShaderNodeMapping")
    mapn.inputs["Rotation"].default_value = (math.radians(90), 0, 0)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = (0.33, 0.29, 0.26, 1)
    ramp.color_ramp.elements[1].position = 0.60
    ramp.color_ramp.elements[1].color = (1.0, 0.99, 0.97, 1)
    mid = ramp.color_ramp.elements.new(0.48)
    mid.color = (0.80, 0.82, 0.88, 1)
    nt.links.new(coord.outputs["Generated"], mapn.inputs["Vector"])
    nt.links.new(mapn.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs[0])
    bg.inputs[1].default_value = 0.65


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
    # True isometric: the direction (1,-1,1) puts the camera at 35.264 deg
    # elevation and 45 deg azimuth, which is what game isometric art uses.
    # Orthographic, so parallel edges stay parallel and tiles line up.
    "iso":     {"loc": (4.0, -4.0, 4.0), "lens": 85, "ortho": True},
}


def setup(camera="product", style="ink"):
    """Build the studio. Call once per render process.

    style "ink" is the cartoon look used for the map, its buildings and the
    characters: flat tone mapping plus a Freestyle outline. style "real" is
    for the auction items themselves — no outline, filmic tone mapping, a
    reflective world and a much higher sample count.
    """
    real = style == "real"
    _clear()
    scene = bpy.context.scene
    _world(real)

    # ---- camera: 3/4, slightly above ----
    preset = CAMERAS.get(camera, CAMERAS["product"])
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = preset["lens"]
    if preset.get("ortho"):
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = 4.0
    cam = bpy.data.objects.new("cam", cam_d)
    cam.location = preset["loc"]
    bpy.context.collection.objects.link(cam)
    _track(cam)
    scene.camera = cam

    # ---- key / rim / fill ----
    # The item rig is tuned for a small subject close to the lens. A building
    # fills far more of the frame, so the same energies clip its pale walls to
    # flat white and the colour drains out; ortho renders get half of it.
    lf = 0.5 if preset.get("ortho") else 1.0
    k = _area("key", (-2.6, -2.2, 3.4), (0, 0, 0), (4.6, 4.6), 330 * lf, (1.0, 0.95, 0.88))
    _track(k)
    r = _area("rim", (2.4, 2.9, 2.2), (0, 0, 0), (3.2, 3.2), 260 * lf, (0.78, 0.87, 1.0))
    _track(r)
    f = _area("fill", (3.0, -1.6, 1.1), (0, 0, 0), (5.2, 5.2), 210 * lf, (1.0, 0.98, 0.96))
    _track(f)

    # Overhead softbox. Without it, any flat horizontal metal face mirrors
    # the empty world and renders near-black — a coin's face reads as a hole.
    # Curved metal never shows this, so it's easy to miss until something flat
    # appears in the catalogue.
    # Buildings are big pale surfaces; the energy tuned for a small metal item
    # clips them to white, so the iso camera gets a gentler box.
    box_energy = 150 * lf
    box = _area("softbox", (0, 0, 5.0), (0, 0, 0), (9.0, 9.0), box_energy, (1.0, 0.98, 0.94))
    box.rotation_euler = (0, 0, 0)

    # ---- film / engine ----
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = REAL_SAMPLES if real else SAMPLES
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 16 if real else 8
    scene.cycles.transparent_max_bounces = 24 if real else 16
    if real:
        # glossy noise is what denoising smears worst on metal
        scene.cycles.glossy_bounces = 8
        scene.cycles.transmission_bounces = 12
        # Caustics are the single most expensive thing here and barely show
        # on a 512px sprite, so they stay off; denoising does the rest.
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        scene.cycles.blur_glossy = 0.6
    scene.render.film_transparent = True
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    if real:
        # Filmic highlight rolloff: Standard clips a specular hit to flat
        # white, which is the other half of why a render looks like plastic.
        try:
            scene.view_settings.view_transform = "AgX"
        except TypeError:
            scene.view_settings.view_transform = "Filmic"
        # AgX desaturates hard by design; without a contrast look the render
        # comes out milky, which reads as unfinished rather than filmic.
        for look in ("AgX - Punchy", "AgX - Medium High Contrast", "Punchy", "None"):
            try:
                scene.view_settings.look = look
                break
            except TypeError:
                continue
        scene.view_settings.exposure = 0.15
    else:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
        _freestyle(scene)
    return scene


def _freestyle(scene):
    """Ink outline pass, matching the UI's 3px #2b1a0e borders."""
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = LINE_PX

    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    lineset = fs.linesets.new("ink")
    lineset.select_silhouette = True
    lineset.select_border = True
    lineset.select_crease = True
    lineset.select_edge_mark = False
    lineset.select_contour = True
    style = lineset.linestyle
    style.color = INK
    style.thickness = LINE_PX
    style.caps = "ROUND"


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
    if cam.data.type == "ORTHO":
        # Distance does not change the size of an orthographic frame; the
        # ortho scale does. Keep the camera well clear of the subject.
        cam.data.ortho_scale = radius * 2.0
        cam.location = centre + direction * (radius * 4.0 + 6.0)
    else:
        fov = cam.data.angle
        cam.location = centre + direction * (radius / math.sin(fov / 2))
    _track(cam, centre)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
