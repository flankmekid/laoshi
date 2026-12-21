"""Shared Laoshi material library, evaluated in the scene builder's namespace."""
base = Path(__file__).resolve().parents[3]
art_root = base / "web/static/yue/v1"
palette = json.loads((base/"art/style/palette.json").read_text(encoding="utf-8-sig"))
ref = palette["study"]["study-landscape.jpg"]
ui = palette["ui"]["light"]
# Surface tints compensate for illumination. The references are final screen values.
swatches = {
    "walnut":"805c48", "endgrain":ref["bookcase"], "plank":"896c5d",
    "plaster":"c9bebb", "linen":"e5dace", "porcelain":"e4e6d9",
    "celadon":"acbfae", "ink":ref["metal"], "stone":"c8bfb6",
    "indigo":ref["mug"], "sage":palette["families"]["desk"][4],
    "leaf":"687e60", "leaf_light":"9fa87a", "leaf_dark":"485d4b",
    "terracotta":"a06350", "brass":ui["sand"], "cinnabar":ui["cinnabar"],
    "jade":ui["jade"], "paper":ui["paper"], "lamp":"ffdc9b",
    "slate":palette["families"]["weekend"][1], "silk":palette["families"]["hanfu"][0]
}
woods = {"walnut","plank","endgrain"}
glazes = {"celadon","porcelain","indigo"}


def linear(value):
    def channel(v):
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return tuple(channel(i/255) for i in bytes.fromhex(value.lstrip("#")))


def mat(color, size=(1,1,1)):
    axis = max(range(3),key=size.__getitem__) if color in woods else None
    key = (color,axis)
    if key in materials:
        return materials[key]
    m = bpy.data.materials.new(color+("-"+ "xyz"[axis] if axis is not None else ""))
    if bpy.app.version < (5,0,0):
        m.use_nodes = True
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    rgb = linear(swatches.get(color,color))
    m.diffuse_color = (*rgb,1)
    shader.inputs["Base Color"].default_value = (*rgb,1)
    shader.inputs["Roughness"].default_value = .29 if color in glazes else .72
    if color in glazes:
        shader.inputs["Coat Weight"].default_value = .24
    if color == "lamp":
        shader.inputs["Emission Color"].default_value = (1,.56,.27,1)
        shader.inputs["Emission Strength"].default_value = 2 if args.night else .55
    if color in woods or color in {"linen","sage","plaster","stone","paper","terracotta"}:
        coord = nodes.new("ShaderNodeTexCoord")
        coord.location = (-990,260)
        scale = nodes.new("ShaderNodeVectorMath")
        scale.operation = "MULTIPLY"
        scale.location = (-800,260)
        freq = {"plaster":3,"linen":155,"sage":100,"stone":22,"paper":72}.get(color,45)
        scale.inputs[1].default_value = tuple(1.7 if i==axis else freq for i in range(3))
        link(coord.outputs["Object"],scale.inputs[0])
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-610,260)
        noise.noise_dimensions = "4D"
        noise.inputs["Scale"].default_value = 1
        noise.inputs["Detail"].default_value = 3
        noise.inputs["Distortion"].default_value = .38 if axis is not None else .05
        info = nodes.new("ShaderNodeObjectInfo")
        info.location = (-800,-100)
        link(info.outputs["Random"],noise.inputs["W"])
        link(scale.outputs[0],noise.inputs["Vector"])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-390,260)
        amount = .39 if axis is not None else .075 if color=="plaster" else .18
        for stop,pos,sign in zip(ramp.color_ramp.elements,(.26,.74),(-1,1)):
            stop.position = pos
            stop.color = (*(c*(1+sign*amount) for c in rgb),1)
        link(noise.outputs["Fac"],ramp.inputs[0])
        link(ramp.outputs[0],shader.inputs["Base Color"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-270,-180)
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = .0016
        link(noise.outputs["Fac"],bump.inputs["Height"])
        link(bump.outputs["Normal"],shader.inputs["Normal"])
    materials[key] = m
    return m


def study_window(left):
    """Project the shipped landscape's outdoor view onto a recessed window panel."""
    source = "study-rain-landscape.jpg" if args.night else "study-landscape.jpg"
    img = bpy.data.images.load(str(art_root/source),check_existing=True)
    img.pack()
    m = bpy.data.materials.new("Hangzhou • "+source)
    if bpy.app.version < (5,0,0):
        m.use_nodes = True
    tree = m.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-590,400)
    emit = tree.nodes.new("ShaderNodeEmission")
    emit.location = (-140,400)
    emit.inputs["Strength"].default_value = .72 if args.night else 1.42
    tree.links.new(tex.outputs["Color"],emit.inputs["Color"])
    tree.links.new(emit.outputs[0],tree.nodes["Material Output"].inputs["Surface"])
    if left:
        verts = [(-2.01,y,z) for y,z in [(-1.46,.98),(1.46,.98),(1.46,2.66),(-1.46,2.66)]]
    else:
        verts = [(x,1.52,z) for x,z in [(-.92,1.11),(.92,1.11),(.92,2.53),(-.92,2.53)]]
    mesh = bpy.data.meshes.new("Outdoor view")
    mesh.from_pydata(verts,[],[(0,1,2,3)])
    uv = mesh.uv_layers.new()
    for loop,xy in zip(uv.data,[(.002,.363),(.36,.411),(.36,.808),(.002,.99)]):
        loop.uv = xy
    panel = bpy.data.objects.new("Courtyard",mesh)
    group.objects.link(panel)
    mesh.materials.append(m)
    panel.visible_shadow = False
    panel.visible_diffuse = False
