"""A miniature Hangzhou lane behind the glass: plane tree, tiled roofs, hedges, hazy trees and sky.

The camera is orthographic, so a real street would show only a sliver. This is a stage set
instead, built at shrinking scale with depth. Everything is real geometry, which gives it
parallax, light and shade. Scenery only shows through the opening, never around the walls.
"""
import math

from mathutils import Vector, noise

from geo import Builder, curve, panel, rng, tube
import stage
from stage import backstage, opts, place, toward_camera
from style import Graph, linear

DAY = dict(sky=("7593b4", "cfdbe5"), cloud="f6f8f9", veil=.95, haze="a9bcc4", air=1.75)
NIGHT = dict(sky=("0d1526", "2a3a58"), cloud="34435f", veil=.35, haze="22304a", air=1.)
MOOD = NIGHT if opts.night else DAY
_cache = {}


def through_opening(g, shader, window):
    """Hide scenery from camera rays that did not pass through the window."""
    if stage.perspective:  # the eye is indoors, so the walls already do this
        g.set(g.output, "Surface", shader)
        return
    view = -toward_camera
    normal, centre = window.inward, window.centre
    at = g.world()
    behind = g.math("SUBTRACT", g.vector("DOT_PRODUCT", at, tuple(normal)), normal.dot(centre))
    hop = g.math("DIVIDE", behind, view.dot(normal))
    shift = g.node("VectorMath", {0: tuple(view), "Scale": hop}, operation="SCALE").outputs[0]
    hit = g.vector("SUBTRACT", g.vector("SUBTRACT", at, shift), tuple(centre))
    across = g.math("ABSOLUTE", g.vector("DOT_PRODUCT", hit, tuple(window.along)))
    height = g.math("ABSOLUTE", g.node("SeparateXYZ", {0: hit}).outputs[2])
    inside = g.math("MULTIPLY", g.math("LESS_THAN", across, window.width / 2 + .02),
                    g.math("LESS_THAN", height, window.height / 2 + .02))
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    shown = g.math("MAXIMUM", inside, g.math("SUBTRACT", 1., camera))
    clear = g.node("BsdfTransparent").outputs[0]
    g.set(g.output, "Surface", g.node("MixShader", {0: shown, 1: clear, 2: shader}).outputs[0])


def paint(window, a, b=None, haze=0., kind="plain"):
    """Matte colour between a and b, fading into the air with distance."""
    key = (a, b, haze, kind)
    if key in _cache:
        return _cache[key]
    g = Graph(f"Outdoor {kind} {a}")
    first, second = linear(a), linear(b or a)
    if kind == "bark":  # plane trees shed plates, leaving cream, olive and brown islands
        at = g.vector("MULTIPLY", g.world(), (1, 1, .62))
        cells = g.node("TexVoronoi", {"Vector": at, "Scale": 32.}).outputs["Color"]
        pick = g.node("SeparateColor", {0: cells}).outputs[0]
        colour = g.mix(g.remap(pick, .46, .56), first, second)
        colour = g.mix(g.remap(pick, .8, .88), colour, linear("6f5b49"))
        colour = g.mix(g.remap(g.noise(at, 30., 4.), .35, .65, .25, 0), colour, linear("4d4238"))
    elif kind == "wash":
        colour = g.mix(g.remap(g.noise(g.world(), 7., 4.), .35, .7), first, second)
    else:
        colour = g.mix(g.node("SeparateXYZ", {0: g.uv()}).outputs[0], first, second)
    matte = g.node("BsdfDiffuse", {"Color": colour}).outputs[0]
    if kind == "leaf":
        through = g.node("BsdfTranslucent", {"Color": g.mix(.5, colour, (.4, .5, .12))}).outputs[0]
        matte = g.node("MixShader", {0: .3, 1: matte, 2: through}).outputs[0]
    air = g.node("Emission", {"Color": linear(MOOD["haze"]), "Strength": 1.}).outputs[0]
    through_opening(g, g.node("MixShader", {0: haze, 1: matte, 2: air}).outputs[0], window)
    _cache[key] = g.material
    return g.material


def glow(window, colour, strength):
    g = Graph("Lit window")
    through_opening(g, g.node("Emission", {"Color": linear(colour), "Strength": strength}).outputs[0], window)
    return g.material


def sky(window):
    g = Graph("Sky")
    deep, pale = (linear(c) for c in MOOD["sky"])
    rise = g.node("SeparateXYZ", {0: g.uv()}).outputs[1]
    drift = g.vector("MULTIPLY", g.uv(), (2.2, 6., 1))
    cloud = g.node("TexNoise", {"Vector": drift, "Scale": 1.3, "Detail": 7., "Roughness": .55,
                                "Distortion": .5}).outputs[0]
    base = g.mix(g.remap(rise, .3, 1.), pale, deep)
    veil = g.math("MULTIPLY", g.remap(cloud, .42, .62), MOOD["veil"])
    colour = g.mix(veil, base, linear(MOOD["cloud"]))
    through_opening(g, g.node("Emission", {"Color": colour, "Strength": MOOD["air"]}).outputs[0], window)
    return g.material


MAPLE = [(0, 0), (.1, -.2), (.34, -.5), (.38, -.24), (.72, -.4), (.66, -.17), (1, 0),
         (.66, .17), (.72, .4), (.38, .24), (.34, .5), (.1, .2)]
OVAL = [(0, 0), (.3, -.32), (.7, -.28), (1, 0), (.7, .28), (.3, .32)]


def leaf_cards(b, spots, size, finish, random, outline=OVAL, face=.5):
    """Add one small folded leaf per (position, outward direction)."""
    n = len(outline)
    for at, out in spots:
        at = Vector(at)
        glance = Vector((random.uniform(-.6, .6), -1, random.uniform(-.1, .8)))
        facing = (Vector(out) * (1 - face) + glance * face
                  + Vector([random.gauss(0, .3) for _ in range(3)])).normalized()
        tip = Vector((random.uniform(-1, 1), random.uniform(-.3, .3), random.uniform(-1.2, .25)))
        tip = (tip - facing * tip.dot(facing)).normalized()
        side = facing.cross(tip)
        s = size * random.uniform(.65, 1.25)
        ring = [at + (tip * u + side * v - facing * (abs(v) * .35 + u * u * .15)) * s for u, v in outline]
        tone = min(1, max(0, random.gauss(.45 + .3 * facing.z, .22)))
        b.patch([*ring, at + tip * .45 * s], [(n, i, (i + 1) % n) for i in range(n)],
                [(tone, 0)] * 3 * n, finish)


def crown(b, centre, radius, count, size, finish, random, squash):
    """Leaves over several overlapping lobes, so a tree has masses and gaps."""
    lobes = [Vector((random.gauss(0, .5), random.gauss(0, .4), random.gauss(0, .42) * squash)) * radius
             for _ in range(9)]
    spots = []
    for _ in range(count):
        out = Vector([random.gauss(0, 1) for _ in range(3)]).normalized()
        spots.append((centre + random.choice(lobes) + out * radius * random.uniform(.36, .52), out))
    leaf_cards(b, spots, size, finish, random)


def house(window, at, scale, width, depth, height, turn, haze, seed):
    random = rng("house", seed)
    wall = paint(window, "e8e8e4", "c6c6c2", haze, "wash")
    tile, ridge = paint(window, "59616a", "747c84", haze), paint(window, "444b53", None, haze)
    timber = paint(window, "7a5640", None, haze)
    pane = glow(window, "ffb55f", 1.6) if opts.night else paint(window, "4d5257", None, haze)
    rise = depth * .36
    shown = 3 if width > .7 else 2
    with place(*at, turn=turn, scale=scale):
        b = Builder()
        b.box((0, 0, height / 2), (width, depth, height), wall)
        for sign in (-1, 1):  # gable ends
            x = sign * (width / 2 - .001)
            b.patch([(x, -depth / 2, height), (x, depth / 2, height), (x, 0, height + rise)],
                    [(0, 1, 2)], [(0, 0)] * 3, wall)
        for i in range(shown):
            x = (i - (shown - 1) / 2) * width / shown * .95 + random.uniform(-.01, .01)
            b.box((x, -depth / 2 - .002, height * .56), (.092, .008, .1), timber)
            for k in (-1, 1):
                b.box((x + k * .0185, -depth / 2 - .006, height * .56), (.026, .004, .07), pane)
        b.build("House")

        roof = Builder()
        eave, run = .055, 14
        span = width / 2 + .045
        rows = max(8, int(width / .021))
        for sign in (-1, 1):  # sags towards the eaves like a timber roof under clay tile
            line = [(sign * t * (depth / 2 + eave), height + rise * (1 - t) ** 1.22 + .016)
                    for t in (k / run for k in range(run + 1))]
            roof.grid([[(x, y, z - .004) for y, z in line] for x in (-span, span)], tile, size=(0, 0))
            for r in range(rows + 1):
                x = -span + 2 * span * r / rows
                path = [(x, y, z + .001 * noise.noise((r * .7, k, seed))) for k, (y, z) in enumerate(line)]
                first, tone = len(roof.uvs), random.random()
                roof.grid(tube(path, .0125, .012, sides=6), tile, closed=True)
                roof.uvs[first:] = [(tone, 0)] * (len(roof.uvs) - first)
        top = height + rise + .02
        lift = [(-span - .02, 0, top + .034), (-span * .86, 0, top + .008), (0, 0, top),
                (span * .86, 0, top + .008), (span + .02, 0, top + .034)]
        roof.grid(tube(curve(lift, 20), .02, .03, sides=8, square=3), ridge, closed=True)
        roof.build("Roof", smooth=60)


TRUNK = [(-.1, 0, -.75), (-.07, 0, 0), (.0, .02, .5), (.1, 0, .95), (.1, .04, 1.4), (.2, 0, 2.0)]
LIMBS = [  # path, thickness at the fork
    ([(.05, 0, .74), (.22, -.06, .94), (.42, -.08, 1.04), (.62, -.12, 1.2)], .062),
    ([(.02, 0, .52), (.24, .1, .67), (.44, .12, .73), (.66, .1, .84)], .046),
    ([(.1, 0, 1.0), (-.1, -.08, 1.22), (-.36, -.12, 1.36), (-.62, -.1, 1.56)], .06),
    ([(0, 0, .56), (-.2, .05, .8), (-.42, .02, .9), (-.66, 0, 1.06)], .04),
    ([(.1, 0, 1.2), (.3, .06, 1.5), (.46, .05, 1.72), (.6, 0, 1.96)], .045),
    ([(.12, 0, 1.36), (0, .05, 1.62), (-.14, .06, 1.8), (-.24, 0, 2.05)], .04),
]


def plane_tree(window):
    random = rng("plane tree")
    bark = paint(window, "b0a58f", "827a64", .03, "bark")
    green = paint(window, "4d694a", "98a773", .05, "leaf")
    wood, leaves = Builder(), Builder()
    girth = [.19, .15, .125, .1, .07, .04]
    wood.grid(tube(curve(TRUNK, 40), girth, girth, up=(0, 1, 0)), bark, closed=True)
    for points, thick in LIMBS:
        path = curve(points, 22)
        wood.grid(tube(path, [thick, thick * .25], [thick, thick * .25], sides=12), bark, closed=True)
        for start in path[7:]:
            if random.random() > .9:
                continue
            heading = Vector((random.uniform(-1, 1), random.uniform(-.7, .5), random.uniform(-.7, .9)))
            end = start + heading.normalized() * random.uniform(.09, .24)
            twig = curve([start, start.lerp(end, .5) + Vector((0, 0, .025)), end - Vector((0, 0, .03))], 6)
            wood.grid(tube(twig, [.011, .004], [.011, .004], sides=6), bark, closed=True)
            spots = []
            for p in twig[1:]:
                for _ in range(random.choice((2, 3, 3, 4))):
                    offset = Vector([random.gauss(0, .042) for _ in range(3)])
                    spots.append((p + offset, offset.normalized()))
            leaf_cards(leaves, spots, .066, green, random, MAPLE, face=.72)
    wood.build("Plane tree", smooth=70)
    leaves.build("Plane tree leaves", smooth=20)


def build(window):
    """Lay the set out in window terms: s metres right, v metres up the glass, t metres away.

    Under camera D those axes run parallel. From the VN eye they fan out, so pieces grow with
    distance to cover the same part of the glass.
    """
    before = set(stage.scene.objects)
    origin = window.centre - Vector((0, 0, window.height / 2))
    if stage.perspective:
        origin += window.along * .4
        origin.z -= .05
    eye = stage.eyes[opts.view][0] if stage.perspective else None
    away = origin - eye if stage.perspective else -toward_camera
    flat = Vector((away.x, away.y, 0))
    reach = flat.length
    flat.normalize()
    right = Vector((flat.y, -flat.x, 0))
    drop = 0 if stage.perspective else toward_camera.z / Vector((toward_camera.x, toward_camera.y)).length
    random = rng("outdoors")

    def grow(t):
        return 1 + t / reach if stage.perspective else 1

    def spot(s, v, t):
        k = grow(t)
        level = eye.z - origin.z if eye else 0
        return Vector((s * k, t, level + (v - level) * k - t * drop))

    def trees(count, v, t, radius, size, colours, haze, leaves, squash=.8):
        b, k = Builder(), grow(t)
        finish = paint(window, *colours, haze, "leaf")
        for i in range(count):
            s = -1.25 + 2.5 * (i + random.uniform(.2, .8)) / count
            crown(b, spot(s, v + random.uniform(-.06, .06), t), k * radius * random.uniform(.75, 1.3), leaves,
                  k * size, finish, random, squash)
        b.build("Trees", smooth=20)

    with place(*origin, turn=math.atan2(right.y, right.x)):
        panel([spot(s, v, 8) for s, v in ((-2.2, -.9), (2.2, -.9), (2.2, 2.7), (-2.2, 2.7))], sky(window), "Sky")
        trees(13, .83, 6.6, .17, .035, ("8598a0", "a9b8ba"), .6, 420)
        trees(11, .72, 5.6, .2, .042, ("5f7a68", "8da08a"), .36, 620)
        lane = [spot(s, v, 5.45) for s, v in ((-2, -.6), (2, -.6), (2, .66), (-2, .66))]
        panel(lane, paint(window, "74876f", "8c9c84", .22, "wash"), "Trees behind the lane")
        for i, (s, v, t, *size, turn, haze) in enumerate([
                (-.95, .40, 5.0, .62, .34, .2, .4, .25), (.0, .5, 5.2, .42, .3, .24, -.5, .25),
                (.95, .46, 5.0, .5, .34, .26, .45, .22), (.55, .24, 4.3, .72, .4, .25, -.3, .12),
                (-.5, .04, 3.9, .86, .48, .25, .38, .08)]):
            house(window, spot(s, v, t), grow(t), *size, turn, haze, i)
        trees(9, .05, 3.6, .17, .05, ("42603f", "84995c"), .08, 620, .7)
        trees(9, -.12, 3.2, .22, .05, ("35523a", "789157"), .04, 800, .7)
        trees(9, -.36, 2.9, .24, .055, ("2f4a34", "6d8750"), .02, 800, .7)
        with place(*spot(-.36, 0, 2.3), scale=grow(2.3)):
            plane_tree(window)
    for ob in set(stage.scene.objects) - before:
        backstage(ob)
