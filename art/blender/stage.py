"""Scene, slots, camera, layers and output. Every other module adds objects through here."""
import argparse
from contextlib import contextmanager
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

STYLE_ID = "laoshi-study-v2"
AZIMUTH, ELEVATION = math.radians(34), math.radians(14)
TOWARD_CAMERA = {
    "A": (1, -1, 1),
    "B": (0, -1, 0),
    "C": (0, -1, .58),
    "D": (math.sin(AZIMUTH), -math.cos(AZIMUTH), math.tan(ELEVATION)),
    "V": (1, -1, 0),
    "P": (1, -1, 0),
}
# Scene cameras as (eye, lens, shift_x, shift_y, yaw). V and P repeat the perspectives measured from
# study-landscape.jpg and study-portrait.jpg. A recipe may replace them with look_from.
eyes = {
    "V": (Vector((1.19, -3.53, 1.335)), 27., -.371, 0., 0.),
    "P": (Vector((-.36, -3.53, 1.335)), 63.7, -.476, .027, 0.),
}

parser = argparse.ArgumentParser()
parser.add_argument("asset")
parser.add_argument("out", type=Path)
parser.add_argument("--view", choices="ABCDVP", default="D")
parser.add_argument("--night", action="store_true")
parser.add_argument("--size", type=int, default=800)
parser.add_argument("--samples", type=int, default=64)
parser.add_argument("--layer")
parser.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="choices a recipe offers")
parser.add_argument("--jobs", type=Path, help="JSON list of production outputs, see produce.py")
opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
toward_camera = Vector(TOWARD_CAMERA[opts.view]).normalized()
perspective = opts.view in "VP"
frame_size = (opts.size, {"V": opts.size * 9 // 16, "P": opts.size * 16 // 9}.get(opts.view, opts.size))
choices = dict(pair.split("=", 1) for pair in opts.set)

slots = {}
opening = None  # the window rooms.shell built, if any
hosts = {}
framed_by = []  # section names that fix the orthographic framing, all of them when empty
_section = None
_frames = [Matrix.Identity(4)]


def look_from(view, eye, lens, shift_x=0., shift_y=0., yaw=0.):
    eyes[view] = (Vector(eye), lens, shift_x, shift_y, yaw)


def section(name, anchor=(0, 0, 0), action=None, on="shell"):
    """Start an independent layer. `on` names the section that receives its contact shadow."""
    global _section
    _section = bpy.data.collections.new(name)
    scene.collection.children.link(_section)
    slots[name] = {"anchor": anchor, "action": action}
    hosts[name] = on


def current():
    return _section.name


@contextmanager
def place(x=0, y=0, z=0, turn=0, scale=1):
    """Build a whole piece around its own origin, then set it down somewhere."""
    local = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Z")
             @ Matrix.Scale(scale, 4))
    _frames.append(_frames[-1] @ local)
    try:
        yield
    finally:
        _frames.pop()


def world_point(point):
    return _frames[-1] @ Vector(point)


def add(ob, matrix=Matrix.Identity(4)):
    ob.matrix_world = _frames[-1] @ matrix
    _section.objects.link(ob)
    return ob


def backstage(ob):
    """Keep an object out of framing and mesh counts, such as scenery and light blockers."""
    ob["backstage"] = True
    return ob


def use_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for device in prefs.devices:
                device.use = device.type == kind
            scene.cycles.device = "GPU"
            return f"{kind} {found[0].name}"
    scene.cycles.device = "CPU"
    return "CPU"


def setup_render():
    scene.render.engine = "CYCLES"
    device = use_gpu()
    cycles = scene.cycles
    cycles.samples = opts.samples
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = .012
    cycles.use_denoising = True
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.max_bounces = 10
    cycles.diffuse_bounces = 6
    cycles.transparent_max_bounces = 256
    cycles.caustics_reflective = cycles.caustics_refractive = False
    cycles.sample_clamp_indirect = 4
    render = scene.render
    render.film_transparent = True
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    render.resolution_percentage = 100
    render.resolution_x, render.resolution_y = frame_size
    scene.view_settings.view_transform = "AgX"
    return device


def visible_meshes():
    return [o for o in scene.objects if o.type == "MESH" and "backstage" not in o]


def frame_camera():
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    if perspective:
        cam.location, cam.data.lens, cam.data.shift_x, cam.data.shift_y, yaw = eyes[opts.view]
        cam.rotation_euler = (math.pi / 2, 0, yaw)
        cam.data.sensor_width, cam.data.sensor_fit = 36, "HORIZONTAL"
        bpy.context.view_layer.update()
        return cam
    cam.data.type = "ORTHO"
    cam.rotation_euler = (-toward_camera).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    framing = [o for name in framed_by for o in bpy.data.collections[name].objects
               if o.type == "MESH" and "backstage" not in o] or visible_meshes()
    points = [o.matrix_world @ Vector(v) for o in framing for v in o.bound_box]
    to_camera = cam.rotation_euler.to_matrix().transposed()
    axes = list(zip(*(to_camera @ p for p in points)))
    centre = Vector([(min(a) + max(a)) / 2 for a in axes])
    cam.location = to_camera.transposed() @ centre + toward_camera * 12
    cam.data.clip_end = 60
    cam.data.ortho_scale = max(max(a) - min(a) for a in axes[:2]) * 1.09
    bpy.context.view_layer.update()
    everything = [o.matrix_world @ Vector(v) for o in visible_meshes() for v in o.bound_box]
    assert all(0 < c < 1 for p in everything for c in world_to_camera_view(scene, cam, p)[:2])
    return cam


def shoot(path, shown, unseen=(), scenery=True, lines=False, glow=None, holdout=()):
    """Render the named sections. `unseen` ones still light and shade the others.

    Lights, and objects marked "lit" such as a lamp shade, follow `glow` instead, which defaults
    to every section. A section in `holdout` cuts the others out without appearing itself.
    """
    glow = slots if glow is None else glow
    for name in slots:
        for ob in bpy.data.collections[name].objects:
            hidden_scenery = "backstage" in ob and "unseen" not in ob and not scenery
            if ob.type == "LIGHT":
                ob.hide_render = name not in glow
                continue
            present = name in shown or ("lit" in ob and name in glow)
            ob.hide_render = not present or hidden_scenery
            ob.is_holdout = False
            if "unseen" not in ob:
                ob.visible_camera = name in shown and name not in unseen
            if name in holdout and ob.visible_camera:
                if "outside" in ob or ob.name.startswith("Glass"):
                    ob.visible_camera = False
                else:
                    ob.is_holdout = True
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    if lines:
        draw_lines(path)
    return read(path)


_passes = {}


def bounds(name, margin=.05, below=.1):
    """The part of the frame a section and its shadow can reach, as a render border."""
    cam = scene.camera
    pts = [world_to_camera_view(scene, cam, o.matrix_world @ Vector(c))
           for o in bpy.data.collections[name].objects if o.type == "MESH" for c in o.bound_box]
    if not pts:
        return None
    x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
    y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
    reach = max(x1 - x0, y1 - y0) * .35 + margin
    return (max(0, x0 - reach), max(0, y0 - reach - below), min(1, x1 + reach), min(1, y1 + reach))


@contextmanager
def border(box):
    render = scene.render
    render.use_border, render.use_crop_to_border = box is not None, False
    if box:
        render.border_min_x, render.border_min_y, render.border_max_x, render.border_max_y = box
    try:
        yield
    finally:
        render.use_border = False


def shadowed(target, layer, receivers, context=(), glow=None, holdout=(), earlier=(), tint=False):
    """Render one section over nothing, with the shadow it casts on `receivers` in the alpha.

    `context` sections are present but unseen while the piece itself is rendered, so they still
    block and bounce light. The shadow is the ratio between the receivers with and without the
    piece, measured with only the `earlier` sections present. Those are cut out of the ratio, since
    the piece already lights them. Stacked in order, the shadows multiply back to the full room.

    With tint the shadow keeps its colour: the least-opaque layer that turns the bare receivers into
    the receivers with the piece, so reflections in a glossy floor and warm bounce come along.
    Returns the piece's own coverage.
    """
    receivers, context = set(receivers) - {layer}, set(context) - {layer}
    earlier = set(earlier) - receivers - {layer}
    around = receivers | earlier
    spare = target.with_name("pass.png")
    key = (frozenset(around), frozenset(earlier), frozenset(glow) if glow is not None else None)
    if key not in _passes:
        _passes.clear()
        _passes[key] = shoot(spare, around, scenery=False, glow=glow, holdout=earlier)
    bare = _passes[key]
    with border(bounds(layer)):
        used = shoot(spare, around | {layer}, unseen={layer}, scenery=False, glow=glow, holdout=earlier)
        piece = shoot(target, receivers | context | {layer}, unseen=receivers | context, lines=True, glow=glow,
                      holdout=holdout)
    inside = used[:, 3] > 0  # outside the border nothing was rendered, so nothing changes
    used[~inside] = bare[~inside]
    spare.unlink()
    solid = piece[:, 3:]
    if tint:
        b = bare[:, :3]
        u = b + smooth(used[:, :3] - b, frame_size)  # render noise would otherwise tint the whole receiver
        lift = np.where(u > b, (u - b) / np.maximum(1 - b, 1e-4), 0)
        drop = np.where(u < b, (b - u) / np.maximum(b, 1e-4), 0)
        shadow = np.clip(np.maximum(lift, drop).max(1) - .012, 0, 1) * (bare[:, 3] > .99)
        a = np.maximum(shadow, 1e-4)[:, None]
        colour = np.clip((u - b * (1 - a)) / a, 0, 1)
    else:
        weights = np.array([.2126, .7152, .0722], dtype=np.float32)
        ratio = (used[:, :3] @ weights + .004) / (bare[:, :3] @ weights + .004)
        shadow = np.clip((1 - ratio - .012) * 1.015, 0, 1) * (bare[:, 3] > .99)
        colour = 0.
    cast = (1 - solid) * shadow[:, None]
    alpha = solid + cast
    write(target, np.hstack([(piece[:, :3] * solid + colour * cast) / np.maximum(alpha, 1e-4), alpha]))
    return solid[:, 0]


def render_layer(layer, path):
    """One slot, lit as it is in the room, with the shadow it casts kept in the alpha.

    The shadow is the ratio between the receiving surfaces with and without the piece, so
    placing the layer over a render of those surfaces darkens them by the right amount.
    """
    if layer not in slots:
        raise ValueError(f"No section named {layer}. Choose from {', '.join(slots)}")
    target = path / "preview.png"
    if layer == "shell":
        shoot(target, {layer}, lines=True)
    else:
        shadowed(target, layer, {"shell", hosts[layer]})


def linework():
    """Emit object identity and surface direction as flat colour, ready for edge detection."""
    m = bpy.data.materials.new("Linework")
    tree = m.node_tree
    info, shape = tree.nodes.new("ShaderNodeObjectInfo"), tree.nodes.new("ShaderNodeNewGeometry")
    split, join = tree.nodes.new("ShaderNodeSeparateXYZ"), tree.nodes.new("ShaderNodeCombineXYZ")
    glow = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(shape.outputs["Normal"], split.inputs[0])
    tree.links.new(info.outputs["Random"], join.inputs[0])
    for axis, socket in ((1, "X"), (2, "Z")):
        half = tree.nodes.new("ShaderNodeMath")
        half.operation = "MULTIPLY_ADD"
        half.inputs[1].default_value = half.inputs[2].default_value = .5
        tree.links.new(split.outputs[socket], half.inputs[0])
        tree.links.new(half.outputs[0], join.inputs[axis])
    tree.links.new(join.outputs[0], glow.inputs["Color"])
    tree.links.new(glow.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    return m


def draw_lines(path):
    """Darken contours by about a pixel, the way the painted backgrounds are drawn."""
    layer, cycles = bpy.context.view_layer, scene.cycles
    keep = (cycles.samples, cycles.use_denoising, scene.view_settings.view_transform)
    parked = [o for o in scene.objects if o.type == "MESH" and not o.hide_render
              and (o.is_shadow_catcher or o.name.startswith(("Glass", "Sky", "Trees"))
                   or ("backstage" in o and not perspective))]
    for ob in parked:
        ob.hide_render = True
    layer.material_override = linework()
    cycles.samples, cycles.use_denoising, scene.view_settings.view_transform = 24, False, "Raw"
    spare = path.with_name("lines.png")
    scene.render.filepath = str(spare)
    bpy.ops.render.render(write_still=True)
    layer.material_override = None
    cycles.samples, cycles.use_denoising, scene.view_settings.view_transform = keep
    for ob in parked:
        ob.hide_render = False
    w, h = frame_size
    guide = read(spare).reshape(h, w, 4)
    guide[..., :3] *= guide[..., 3:]
    spare.unlink()
    edge = np.zeros((h, w), dtype=np.float32)
    across = np.abs(guide[:, 1:] - guide[:, :-1]).max(2)
    upward = np.abs(guide[1:] - guide[:-1]).max(2)
    edge[:, 1:] = across
    edge[1:] = np.maximum(edge[1:], upward)
    ink = np.clip((edge - .05) / .3, 0, 1) * (.32 if perspective else .2)
    art = read(path).reshape(h, w, 4)
    art[..., :3] *= 1 - ink[..., None] * np.array([.82, .92, 1.], dtype=np.float32)
    write(path, art)


def smooth(values, size, radius=3):
    """Box blur of flat (pixels, channels) values on a size[0] by size[1] frame."""
    w, h = size
    out = values.reshape(h, w, -1)
    for axis in (0, 1):
        pad = [(0, 0)] * 3
        pad[axis] = (radius + 1, radius)
        total = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
        out = (np.take(total, range(2 * radius + 1, total.shape[axis]), axis=axis)
               - np.take(total, range(0, total.shape[axis] - 2 * radius - 1), axis=axis)) / (2 * radius + 1)
    return out.reshape(values.shape)


def read(path):
    img = bpy.data.images.load(str(path))
    px = np.empty(len(img.pixels), dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(-1, 4)


def write(path, pixels, grey=False):
    img = bpy.data.images.new("Output", *frame_size, alpha=True)
    if grey:
        pixels = np.repeat(pixels.reshape(-1, 1), 4, 1)
        pixels[:, 3] = 1
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(pixels.ravel())
    img.filepath_raw, img.file_format = str(path), "PNG"
    img.save()
    bpy.data.images.remove(img)


def finish(device):
    cam = frame_camera()
    for name, slot in slots.items():
        at = world_to_camera_view(scene, cam, Vector(slot["anchor"]))
        slot["uv"] = [round(at.x, 5), round(1 - at.y, 5)]
        slot["depth"] = round(at.z, 4)
        slot["meshes"] = len([o for o in bpy.data.collections[name].objects if "backstage" not in o])
    path = opts.out.resolve()
    path.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(path / "scene.blend"), compress=True)
    if opts.jobs:
        import production
        production.run(json.loads(opts.jobs.read_text(encoding="utf-8")), path, device)
        return
    if opts.layer:
        render_layer(opts.layer, path)
    else:
        shoot(path / "preview.png", slots, lines=True)
    manifest = dict(asset=opts.asset, view=opts.view, style=STYLE_ID, night=opts.night,
                    layer=opts.layer, size=opts.size, samples=opts.samples, device=device,
                    height=frame_size[1], scale=None if perspective else cam.data.ortho_scale,
                    slots={k: v for k, v in slots.items() if v["meshes"]})
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2))
