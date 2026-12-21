"""Render a list of production outputs from one built scene. produce.py writes the list.

Each output is a folder named by its ID with preview.png and record.json. Kinds:

full   the sections in `shown`, as one picture
layer  one section with its contact shadow, see stage.shadowed. Also writes solid.png, the
       piece's own coverage without the shadow, for hit areas
mask   white where the named sections or objects are visible, black elsewhere
"""
import json
import time

import bpy
from mathutils import Vector
import numpy as np

import stage
from stage import opts, scene, shoot, slots


def mask_material():
    """Flat white for objects with pass index 1, black for the rest."""
    m = bpy.data.materials.new("Mask")
    tree = m.node_tree
    info, glow = tree.nodes.new("ShaderNodeObjectInfo"), tree.nodes.new("ShaderNodeEmission")
    tree.links.new(info.outputs["Object Index"], glow.inputs["Strength"])
    glow.inputs["Color"].default_value = (1, 1, 1, 1)
    out = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
    tree.links.new(glow.outputs[0], out.inputs[0])
    return m


def opening_card(window):
    """A sheet just outside the glass, standing in for the view."""
    import geo
    c, along, up = window.centre - window.inward * .02, window.along, Vector((0, 0, 1))
    w, h = window.width / 2 + .01, window.height / 2 + .01
    corners = [c - along * w - up * h, c + along * w - up * h, c + along * w + up * h, c - along * w + up * h]
    b = geo.Builder()
    b.patch(corners, [(0, 1, 2, 3)], [(0, 0)] * 4, "unseen")
    mesh = bpy.data.meshes.new("Opening card")
    mesh.from_pydata(b.verts, [], b.faces)
    card = bpy.data.objects.new("Opening card", mesh)
    scene.collection.objects.link(card)
    return card


def mask(out, path):
    white = out["white"]
    names = set(white.get("sections", ()))
    prefixes = tuple(white.get("objects", ()))
    shown = set(out["shown"] or slots)
    card = opening_card(stage.opening) if white.get("opening") else None
    scenery = bool(prefixes)
    for name in slots:
        for ob in bpy.data.collections[name].objects:
            if ob.type == "LIGHT":
                continue
            outdoors = "backstage" in ob and "unseen" not in ob
            ob.hide_render = name not in shown or (outdoors and not scenery) or ob.name.startswith("Glass")
            ob.visible_camera = "unseen" not in ob
            ob.is_holdout = False
            ob.pass_index = int(name in names or ob.name.startswith(prefixes))
    if card:
        card.pass_index = 1
    layer, cycles = bpy.context.view_layer, scene.cycles
    keep = (cycles.samples, cycles.use_denoising, scene.view_settings.view_transform)
    layer.material_override = mask_material()
    cycles.samples, cycles.use_denoising, scene.view_settings.view_transform = 16, False, "Raw"
    scene.render.filepath = str(path / "preview.png")
    bpy.ops.render.render(write_still=True)
    layer.material_override = None
    cycles.samples, cycles.use_denoising, scene.view_settings.view_transform = keep
    if card:
        bpy.data.objects.remove(card)
    px = stage.read(path / "preview.png")
    stage.write(path / "preview.png", px[:, 0] * px[:, 3], grey=True)


def run(outputs, root, device):
    cam = scene.camera
    for out in outputs:
        path = root / out["id"]
        path.mkdir(parents=True, exist_ok=True)
        start = time.time()
        glow = set(out["glow"]) if "glow" in out else None
        if out["kind"] == "full":
            shoot(path / "preview.png", set(out["shown"] or slots), lines=True, glow=glow)
        elif out["kind"] == "layer" and not out.get("receivers"):
            px = shoot(path / "preview.png", {out["layer"]}, lines=True, glow=glow)
            stage.write(path / "solid.png", px[:, 3], grey=True)
        elif out["kind"] == "layer":
            solid = stage.shadowed(path / "preview.png", out["layer"], out["receivers"], out.get("context", ()),
                                   glow, out.get("holdout", ()), out.get("earlier", ()), out.get("tint", False))
            stage.write(path / "solid.png", solid, grey=True)
        else:
            mask(out, path)
        record = dict(out, view=opts.view, night=opts.night, size=stage.frame_size[0], height=stage.frame_size[1],
                      samples=16 if out["kind"] == "mask" else opts.samples, choices=stage.choices,
                      style=stage.STYLE_ID, device=device, seconds=round(time.time() - start, 1),
                      blender=bpy.app.version_string,
                      scale=None if stage.perspective else cam.data.ortho_scale,
                      camera=[list(row) for row in cam.matrix_world],
                      slots={k: v for k, v in slots.items() if k in out.get("shown", [out.get("layer")])
                             or k == out.get("layer")})
        (path / "record.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
        print(f"[production] {out['id']} {record['seconds']}s", flush=True)
