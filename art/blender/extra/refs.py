"""Reference passes for painted backgrounds: a depth map and a colour-coded object map.

Recipes for story environments call install(), which teaches production's mask job two more
kinds of output without touching the release toolkit:

white={"depth": True}            16-bit inverse depth, near is white, spread between the 1st and
                                 99.5th percentile of what the camera sees; the sky is black
white={"segments": [s1, s2...]}  one flat colour per listed section, black elsewhere
"""
import bpy
from mathutils import Vector

import production
import stage
from stage import scene, slots

_plain = production.mask


def colour(k):
    """Well-separated hues, the same for a given index in every scene."""
    import colorsys
    return colorsys.hsv_to_rgb((k * .618034) % 1, .75, .95)


def override(build):
    m = bpy.data.materials.new("Reference pass")
    tree = m.node_tree
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    glow = tree.nodes.new("ShaderNodeEmission")
    build(tree, glow)
    tree.links.new(glow.outputs[0], out.inputs[0])
    return m


def depth_range():
    cam = scene.camera
    eye = cam.matrix_world.translation
    far = 0.
    for ob in scene.objects:
        if ob.type == "MESH" and not ob.hide_render and not ob.name.startswith(("Sky", "Hills")):
            for c in ob.bound_box:
                far = max(far, (ob.matrix_world @ Vector(c) - eye).length)
    return .3, min(far, 120.)


def reference(out, path):
    white = out["white"]
    if not ("depth" in white or "segments" in white):
        return _plain(out, path)
    shown = set(out["shown"] or slots)
    legend = {name: k + 1 for k, name in enumerate(white.get("segments", ()))}
    for name in slots:
        for ob in bpy.data.collections[name].objects:
            if ob.type == "LIGHT":
                continue
            ob.hide_render = name not in shown
            ob.pass_index = legend.get(name, 0)
    if "depth" in white:
        near, far = depth_range()

        def build(tree, glow):  # plain distance over `far`, turned into inverse depth after the render
            cam = tree.nodes.new("ShaderNodeCameraData")
            scale = tree.nodes.new("ShaderNodeMath")
            scale.operation = "DIVIDE"
            scale.inputs[1].default_value = far
            tree.links.new(cam.outputs["View Distance"], scale.inputs[0])
            tree.links.new(scale.outputs[0], glow.inputs["Color"])
    else:
        def build(tree, glow):
            info = tree.nodes.new("ShaderNodeObjectInfo")
            hue = tree.nodes.new("ShaderNodeMath")
            hue.operation = "FRACT"
            times = tree.nodes.new("ShaderNodeMath")
            times.operation = "MULTIPLY"
            times.inputs[1].default_value = .618034
            tree.links.new(info.outputs["Object Index"], times.inputs[0])
            tree.links.new(times.outputs[0], hue.inputs[0])
            hsv = tree.nodes.new("ShaderNodeCombineColor")
            hsv.mode = "HSV"
            tree.links.new(hue.outputs[0], hsv.inputs[0])
            hsv.inputs[1].default_value, hsv.inputs[2].default_value = .75, .95
            gate = tree.nodes.new("ShaderNodeMath")  # index 0 stays black
            gate.operation = "MINIMUM"
            gate.inputs[1].default_value = 1.
            tree.links.new(info.outputs["Object Index"], gate.inputs[0])
            tree.links.new(hsv.outputs[0], glow.inputs["Color"])
            tree.links.new(gate.outputs[0], glow.inputs["Strength"])
    layer, cycles, settings = bpy.context.view_layer, scene.cycles, scene.render.image_settings
    keep = (cycles.samples, cycles.use_denoising, scene.view_settings.view_transform, scene.view_settings.look,
            settings.color_depth, scene.render.film_transparent, cycles.filter_width)
    layer.material_override = override(build)
    cycles.samples, cycles.use_denoising = 16, False
    scene.view_settings.view_transform, scene.view_settings.look = "Raw", "None"
    settings.color_depth, scene.render.film_transparent = "16", False
    if "segments" in white:
        cycles.filter_width = .01  # hard edges, so every pixel names one object
    scene.render.filepath = str(path / "preview.png")
    bpy.ops.render.render(write_still=True)
    layer.material_override = None
    (cycles.samples, cycles.use_denoising, scene.view_settings.view_transform, scene.view_settings.look,
     settings.color_depth, scene.render.film_transparent, cycles.filter_width) = keep
    if legend:
        out["legend"] = {name: [round(c, 4) for c in colour(k)] for name, k in legend.items()}
    if "depth" in white:
        out["depth_range"] = inverse_depth(path / "preview.png", far)


def inverse_depth(path, far):
    """Rewrite a distance render as normalized inverse depth. Returns the metres it spans."""
    import numpy as np
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    dist = px.reshape(h, w, 4)[..., 0] * far
    seen = (dist > .01) & (dist < far * .999)
    inv = np.where(seen, 1 / np.maximum(dist, .01), 0)
    lo, hi = np.percentile(inv[seen], (1, 99.5)) if seen.any() else (0, 1)
    value = np.where(seen, np.clip((inv - lo) / max(hi - lo, 1e-6), 0, 1) * .95 + .05, 0)
    out = np.dstack([value, value, value, np.ones_like(value)]).astype(np.float32)
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    return [round(float(1 / hi), 3), round(float(1 / max(lo, 1e-6)), 3)]


def install():
    production.mask = reference
