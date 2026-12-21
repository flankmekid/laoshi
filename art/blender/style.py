"""Shared Laoshi materials. Ask for one by name with mat("walnut").

Colours come from art/style/palette.json, surface detail from the CC0 maps in art/textures.
Maps only supply luminance and relief, so every surface stays inside the palette.
"""
import json
from pathlib import Path

import bpy
import numpy as np

import stage

art = Path(__file__).resolve().parents[1]
palette = json.loads((art / "style/palette.json").read_text(encoding="utf-8-sig"))
shipped_art = art.parent / "web/static/yue/v1"
study = palette["study"]["study-landscape.jpg"]
ui = palette["ui"]["light"]
families = palette["families"]

# Albedo before lighting. The palette entries are the finished, lit values to aim for.
swatches = {
    "walnut": "785541", "endgrain": "5c4132", "plank": "7d5f4b",
    "plaster": "c9bdb9", "cut": "a89c92", "stone": "b9b2ab",
    "ink": study["metal"], "brass": ui["sand"], "steel": "b9bcbd",
    "linen": "e0d6c9", "sage": "8c9a86", "silk": families["hanfu"][0],
    "slate": families["weekend"][1], "navy": "323c52", "rust": "8c5e4d", "jute": "bda487",
    "celadon": "a9c2ae", "porcelain": "e6e6da", "mug": "55728c",
    "paper": ui["paper"], "pages": "e6dac6", "terracotta": "9c6851",
    "leaf": "5f7a56", "leaf_light": "8a9d69", "leaf_dark": "3f5844",
    "cinnabar": ui["cinnabar"], "jade": ui["jade"], "lamp": "ffe2b4",
}
WOODS = {"walnut": (.9, .47), "endgrain": (.8, .5), "plank": (.6, .31)}  # figure, roughness
FABRICS = {"linen", "sage", "silk", "slate", "navy", "rust", "jute"}
GLAZES = {"celadon", "porcelain", "mug"}
_cache = {}


def linear(value):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return tuple(channel(i / 255) for i in bytes.fromhex(value.lstrip("#")))


def scaled(rgb, k):
    return tuple(min(1, c * k) for c in rgb)


class Graph:
    """Short notation for shader nodes. Inputs may be sockets or plain values."""

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.tree = self.material.node_tree
        self.bsdf = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")
        self.output = next(n for n in self.tree.nodes if n.type == "OUTPUT_MATERIAL")

    def set(self, node, key, value):
        socket = node.inputs[key]
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif socket.type == "RGBA" and len(value) == 3:
            socket.default_value = (*value, 1)
        else:
            socket.default_value = value

    def node(self, kind, inputs=None, **props):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in props.items():
            setattr(node, key, value)
        for key, value in (inputs or {}).items():
            self.set(node, key, value)
        return node

    def surface(self, **values):
        for key, value in values.items():
            self.set(self.bsdf, key.replace("_", " "), value)

    def math(self, op, a, b=0., c=0.):
        return self.node("Math", {0: a, 1: b, 2: c}, operation=op).outputs[0]

    def vector(self, op, a, b=(0, 0, 0)):
        node = self.node("VectorMath", {0: a, 1: b}, operation=op)
        return node.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def remap(self, value, lo, hi, out_lo=0., out_hi=1.):
        return self.node("MapRange", {0: value, 1: lo, 2: hi, 3: out_lo, 4: out_hi}).outputs[0]

    def mix(self, factor, a, b, blend="MIX"):
        node = self.node("Mix", data_type="RGBA", blend_type=blend)
        for index, value in ((0, factor), (6, a), (7, b)):
            self.set(node, index, value)
        return node.outputs[2]

    def noise(self, vector, scale, detail=3., **extra):
        return self.node("TexNoise", {"Vector": vector, "Scale": scale, "Detail": detail, **extra}).outputs[0]

    def image(self, asset, key, vector, **props):
        node = self.node("TexImage", {"Vector": vector}, **props)
        node.image = texture(asset, key)
        return node.outputs["Color"]

    def relative(self, colour, asset):
        """Luminance of a map divided by its average, so 1 means unchanged."""
        return self.math("DIVIDE", self.node("RGBToBW", {0: colour}).outputs[0], average(asset))

    def world(self):
        return self.node("NewGeometry").outputs["Position"]

    def uv(self):
        return self.node("TexCoord").outputs["UV"]

    def random(self):
        return self.node("ObjectInfo").outputs["Random"]

    def edges(self, radius):
        """0 on flat areas, 1 on a hard corner."""
        rounded = self.node("Bevel", {"Radius": radius}, samples=6).outputs[0]
        flat = self.node("NewGeometry").outputs["Normal"]
        return self.remap(self.vector("DOT_PRODUCT", rounded, flat), .985, .8)

    def bump(self, height, distance, strength=1., normal=None):
        inputs = {"Height": height, "Distance": distance, "Strength": strength}
        if normal is not None:
            inputs["Normal"] = normal
        return self.node("Bump", inputs).outputs[0]


def texture(asset, key):
    path = art / "textures" / f"{asset}_{key}.jpg"
    if not path.is_file():
        raise FileNotFoundError(f"{path.name} is missing. Run python art/textures/fetch.py")
    img = bpy.data.images.load(str(path), check_existing=True)
    if key != "diff":
        img.colorspace_settings.name = "Non-Color"
    return img


def average(asset):
    if asset not in _cache:
        img = texture(asset, "diff")
        px = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(px)
        srgb = px.reshape(-1, 4)[::37, :3]
        lin = np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4)
        _cache[asset] = float((lin @ [.2126, .7152, .0722]).mean())
    return _cache[asset]


def per_object(g, spread=(17.3, 29.1)):
    """UVs in metres, shifted so two boards never show the same piece of timber."""
    shift = g.node("CombineXYZ", {0: g.math("MULTIPLY", g.random(), spread[0]),
                                  1: g.math("MULTIPLY", g.random(), spread[1])}).outputs[0]
    return g.vector("ADD", g.uv(), shift)


def wood(g, rgb, figure, rough):
    quiet, bold = "european_walnut_veneer_04", "black_walnut_veneer_02"
    uv = per_object(g)
    fine = g.relative(g.image(quiet, "diff", uv), quiet)
    streaks = g.relative(g.image(bold, "diff", g.vector("MULTIPLY", uv, (.55, .8, 1))), bold)
    tone = g.noise(g.vector("MULTIPLY", uv, (.6, 5, 1)), 1., 2.)
    grain = g.math("MULTIPLY", g.math("POWER", fine, 2.2), g.math("POWER", streaks, figure))
    grain = g.math("MULTIPLY", grain, g.remap(tone, .3, .7, .84, 1.16))
    grain = g.math("MULTIPLY", grain, g.remap(g.random(), 0, 1, .8, 1.2))
    r, gr, b = rgb
    dark, light = (r * .42, gr * .38, b * .37), (r * 1.5, gr * 1.5, b * 1.46)
    colour = g.mix(g.remap(grain, .45, 1.55), dark, light)
    # Corners rub pale where hands touch them, in patches rather than as an outline.
    wear = g.math("MULTIPLY", g.edges(.004), g.remap(g.noise(g.world(), 9.), .4, .7, .08, .5))
    colour = g.mix(wear, colour, scaled(light, 1.35))
    relief = g.node("NormalMap", {"Strength": .5, "Color": g.image(quiet, "nor", uv)}).outputs[0]
    polish = g.remap(g.image(quiet, "rough", uv), .4, .75, rough - .07, rough + .13)
    polish = g.math("ADD", polish, g.remap(g.noise(g.world(), 3.5), .3, .7, -.05, .07))
    g.surface(Base_Color=colour, Roughness=polish, Normal=relief, Specular_IOR_Level=.36)


def plaster(g, rgb, depth=1.):
    at = g.world()
    clouds = g.remap(g.noise(at, 1.3, 4., Distortion=.6), .3, .7, .92, 1.07)
    trowel = g.remap(g.noise(g.vector("MULTIPLY", at, (1, 1, 2.4)), 5., 5., Distortion=1.2), .3, .7, .965, 1.03)
    shade = g.math("MULTIPLY", clouds, trowel)
    warm = g.mix(g.noise(at, .8, 2.), rgb, (rgb[0] * 1.01, rgb[1] * .98, rgb[2] * .965))
    grey = g.node("CombineColor", {0: shade, 1: shade, 2: shade}).outputs[0]
    relief = g.bump(g.noise(at, 3., 3.), .004, .5 * depth)
    relief = g.bump(g.noise(at, 170., 3.), .0006, .5 * depth, relief)
    g.surface(Base_Color=g.mix(1., warm, grey, "MULTIPLY"), Roughness=.88, Normal=relief)


def stone(g, rgb):
    at = g.world()
    speck = g.remap(g.noise(at, 130., 4.), .36, .62, .68, 1.18)
    cloud = g.remap(g.noise(at, 6., 4.), .3, .7, .88, 1.1)
    shade = g.math("MULTIPLY", speck, cloud)
    colour = g.mix(1., rgb, g.node("CombineColor", {0: shade, 1: shade, 2: shade}).outputs[0], "MULTIPLY")
    colour = g.mix(g.math("MULTIPLY", g.edges(.005), .35), colour, scaled(rgb, 1.3))
    g.surface(Base_Color=colour, Roughness=.62, Normal=g.bump(g.noise(at, 90., 4.), .0012, .5))


def fabric(g, rgb, coarse=1.):
    uv = g.vector("MULTIPLY", per_object(g), (1.9 / coarse, 1.9 / coarse, 1))
    cloth = "rough_linen"
    weave = g.math("POWER", g.relative(g.image(cloth, "diff", uv), cloth), 2.4)
    faded = g.remap(g.noise(g.world(), 5., 3.), .3, .7, .92, 1.07)
    shade = g.math("MULTIPLY", weave, faded)
    colour = g.mix(1., rgb, g.node("CombineColor", {0: shade, 1: shade, 2: shade}).outputs[0], "MULTIPLY")
    relief = g.node("NormalMap", {"Strength": .9, "Color": g.image(cloth, "nor", uv)}).outputs[0]
    g.surface(Base_Color=colour, Roughness=.9, Normal=relief, Sheen_Weight=.1,
              Sheen_Roughness=.5, Sheen_Tint=(1, .97, .93), Specular_IOR_Level=.2)


def glaze(g, rgb, name):
    """Thin and pale over lips and ridges, pooled and darker where it gathers."""
    at = g.node("TexCoord").outputs["Object"]
    depth = g.node("AmbientOcclusion", {"Distance": .025}, samples=8).outputs["AO"]
    pooled = g.mix(g.remap(depth, .35, .95), (rgb[0] * .5, rgb[1] * .62, rgb[2] * .58), rgb)
    drift = g.remap(g.noise(at, 22., 3.), .3, .7, 0, .22)
    colour = g.mix(drift, pooled, scaled(rgb, .8))
    pale = tuple(c + (p - c) * .7 for c, p in zip(rgb, linear(swatches["porcelain"])))
    colour = g.mix(g.math("MULTIPLY", g.edges(.0022), .75), colour, pale)
    if name == "celadon":
        cracks = g.node("TexVoronoi", {"Vector": at, "Scale": 95.}, feature="DISTANCE_TO_EDGE").outputs[0]
        colour = g.mix(g.remap(cracks, .0, .022, .16, 0), colour, (rgb[0] * .4, rgb[1] * .42, rgb[2] * .34))
    specks = g.remap(g.noise(at, 260., 1.), .74, .78, 0, .35)
    colour = g.mix(specks, colour, scaled(rgb, .35))
    g.surface(Base_Color=colour, Roughness=.34, Coat_Weight=.7, Coat_Roughness=.12,
              Subsurface_Weight=.12, Subsurface_Radius=(.006, .006, .005), Subsurface_Scale=.5,
              Normal=g.bump(g.noise(at, 28., 2.), .0012, .35))


def glass(g, *_):
    # Straight-through panes keep the daylight clean. Only the surface reflects.
    clear = g.node("BsdfTransparent", {"Color": (.94, .965, .96)}).outputs[0]
    shine = g.node("BsdfGlossy", {"Roughness": .03, "Color": (.9, .95, 1)}).outputs[0]
    facing = g.math("MULTIPLY", g.node("Fresnel", {"IOR": 1.5}).outputs[0], .16)
    seen = g.node("LightPath").outputs["Is Camera Ray"]
    pane = g.node("MixShader", {0: g.math("MULTIPLY", facing, seen), 1: clear, 2: shine}).outputs[0]
    g.set(g.output, "Surface", pane)


def metal(g, rgb, name):
    along = g.noise(g.vector("MULTIPLY", g.uv(), (6, 900, 1)), 1., 2.)
    if name == "ink":  # powder-coated window frames
        rub = g.math("MULTIPLY", g.edges(.003), .3)
        g.surface(Base_Color=g.mix(rub, scaled(rgb, .85), scaled(rgb, 3.)), Specular_IOR_Level=.4,
                  Roughness=g.remap(g.noise(g.world(), 14.), .3, .7, .42, .58))
        return
    g.surface(Base_Color=g.mix(g.remap(g.noise(g.world(), 30.), .4, .7, 0, .4), rgb, scaled(rgb, .55)),
              Metallic=1., Roughness=g.remap(along, .3, .7, .26, .42), Anisotropic=.5)


def cover(g, rgb):
    """Book cloth and card. Faded by light, rubbed at the edges."""
    at = g.node("TexCoord").outputs["Object"]
    fade = g.remap(g.noise(at, 11., 4.), .3, .7, 0, .22)
    grey = tuple(.6 * c + .4 * sum(rgb) / 3 * 1.35 for c in rgb)
    colour = g.mix(fade, rgb, grey)
    rubbed = g.math("MULTIPLY", g.edges(.002), g.remap(g.noise(at, 40.), .4, .65, .1, .6))
    colour = g.mix(rubbed, colour, tuple(.5 * c + .28 for c in rgb))
    g.surface(Base_Color=colour, Roughness=.74, Normal=g.bump(g.noise(at, 600., 2.), .0004, .5))


def pages(g, rgb):
    sheets = g.noise(g.vector("MULTIPLY", g.uv(), (4, 900, 1)), 1., 2.)
    colour = g.mix(g.remap(sheets, .3, .62), scaled(rgb, .55), rgb)
    g.surface(Base_Color=colour, Roughness=.9, Normal=g.bump(sheets, .0007, .6))


def paper(g, rgb):
    at = g.world()
    fibre = g.remap(g.noise(at, 60., 4.), .3, .7, 0, .1)
    g.surface(Base_Color=g.mix(fibre, rgb, scaled(rgb, .78)), Roughness=.9, Subsurface_Weight=.05,
              Normal=g.bump(g.noise(at, 120., 2.), .0004, .4))


def terracotta(g, rgb):
    at = g.node("TexCoord").outputs["Object"]
    bloom = g.remap(g.noise(at, 9., 5.), .45, .7, 0, .45)
    colour = g.mix(bloom, rgb, (.62, .5, .42))
    throwing = g.noise(g.vector("MULTIPLY", at, (1, 1, 90)), 1., 2.)
    g.surface(Base_Color=colour, Roughness=.86, Normal=g.bump(throwing, .0012, .5))


def leaf(g, rgb):
    """UV: u runs from stalk to tip, v from edge to edge with the midrib at 0.5."""
    split = g.node("SeparateXYZ", {0: g.uv()})
    u, v = split.outputs[0], split.outputs[1]
    side = g.math("ABSOLUTE", g.math("SUBTRACT", v, .5))
    midrib = g.remap(side, .0, .035, 1, 0)
    veins = g.math("SINE", g.math("MULTIPLY", g.math("SUBTRACT", u, g.math("MULTIPLY", side, .5)), 62.))
    veins = g.math("MULTIPLY", g.remap(veins, .8, 1.), .28)
    tone = g.remap(g.random(), 0, 1, .75, 1.3)
    blotch = g.remap(g.noise(g.node("TexCoord").outputs["Object"], 12.), .3, .7, .82, 1.15)
    shade = g.math("MULTIPLY", tone, blotch)
    body = g.mix(1., rgb, g.node("CombineColor", {0: shade, 1: shade, 2: shade}).outputs[0], "MULTIPLY")
    pale = (rgb[0] * 1.9 + .03, rgb[1] * 1.6 + .03, rgb[2] * 1.5)
    colour = g.mix(g.math("MAXIMUM", g.math("MULTIPLY", midrib, .7), veins), body, pale)
    g.surface(Base_Color=colour, Roughness=.56, Specular_IOR_Level=.3,
              Normal=g.bump(g.math("ADD", midrib, veins), .002, .4))
    through = g.node("BsdfTranslucent", {"Color": g.mix(.5, colour, (.35, .42, .08))}).outputs[0]
    g.set(g.output, "Surface",
          g.node("MixShader", {0: .18, 1: g.bsdf.outputs[0], 2: through}).outputs[0])


def unseen(g, *_):
    """The walls and ceiling behind the viewer, faintly lit by the rest of the flat."""
    night = stage.opts.night
    g.surface(Base_Color=linear(swatches["plaster"]), Roughness=1.,
              Emission_Color=(.75, .78, 1) if night else (1, .97, .95), Emission_Strength=.05 if night else .21)


def soil(g, *_):
    at = g.world()
    g.surface(Base_Color=g.mix(g.remap(g.noise(at, 90., 5.), .35, .65), (.012, .008, .006), (.07, .048, .034)),
              Roughness=1., Normal=g.bump(g.noise(at, 70., 5.), .012, 1.))


def lamp(g, rgb):
    """Ribbed paper. Glows from the bulb placed inside it."""
    through = g.node("BsdfTranslucent", {"Color": rgb}).outputs[0]
    g.surface(Base_Color=scaled(linear(swatches["paper"]), .95), Roughness=.9)
    g.set(g.output, "Surface",
          g.node("MixShader", {0: .55, 1: g.bsdf.outputs[0], 2: through}).outputs[0])


def liquid(g, rgb):
    g.surface(Base_Color=rgb, Roughness=.12, Specular_IOR_Level=.3)


def picture(path, size=None):
    """Shipped project artwork on a matte sheet. UVs cover the panel from 0 to 1."""
    key = ("picture", str(path))
    if key not in _cache:
        g = Graph(Path(path).stem)
        node = g.node("TexImage", {"Vector": g.uv()})
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.pack()
        g.surface(Base_Color=node.outputs["Color"], Roughness=.92)
        _cache[key] = g.material
    return _cache[key]


def mat(name, finish=None):
    """A named swatch, or any hex value together with a finish such as "cover"."""
    key = (name, finish)
    if key in _cache:
        return _cache[key]
    rgb = None if name in {"glass", "soil", "unseen"} else linear(swatches.get(name, name))
    g = Graph(name + (f" {finish}" if finish else ""))
    if rgb:
        g.material.diffuse_color = (*rgb, 1)
    special = {"plaster": plaster, "stone": stone, "glass": glass, "pages": pages, "paper": paper,
               "terracotta": terracotta, "soil": soil, "lamp": lamp, "unseen": unseen}
    finishes = {"cover": cover, "fabric": fabric, "liquid": liquid, "paper": paper}
    if finish:
        finishes[finish](g, rgb)
    elif name in WOODS:
        wood(g, rgb, *WOODS[name])
    elif name in FABRICS:
        fabric(g, rgb, 2.6 if name == "jute" else 1.)
    elif name in GLAZES:
        glaze(g, rgb, name)
    elif name in special:
        special[name](g, rgb)
    elif name in {"ink", "brass", "steel"}:
        metal(g, rgb, name)
    elif name.startswith("leaf"):
        leaf(g, rgb)
    elif name == "cut":
        plaster(g, rgb, .5)
    else:
        cover(g, rgb)
    _cache[key] = g.material
    return g.material
