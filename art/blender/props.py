"""Books, ceramics and the other small things a room is lived in with."""
import math

import bpy
from mathutils import Matrix, Vector
import numpy as np

from geo import Builder, box, curve, lathe, rng, sweep, tube
import light
from stage import opts, place, world_point
from style import Graph, linear, picture, shipped_art

SPINES = ["#4a5d76", "#677585", "#56695d", "#748069", "#cfc0a8", "#d9cdb8", "#c8b79c", "#9b7650",
          "#6f4a4c", "#604650", "#3f4a5d", "#d4c9b9", "#8a7a68", "#4a5560"]


def book(thick, deep, tall, cover, seed=0, hard=True, matrix=Matrix.Identity(4)):
    """Upright, spine towards -y, resting on its lower edge with the left corner at x=0."""
    r = rng("book", seed, round(thick, 4))
    b = Builder()
    board, over = (.0028, .0035) if hard else (.0009, 0)
    finish = (cover, "cover")
    block = thick - 2 * board
    curl = min(.0045, block * .22) if hard else .0008
    steps = 7
    wave = [(k / steps, math.sin(math.pi * k / steps)) for k in range(steps + 1)]
    # Page block with the fore-edge hollowed to match the rounded spine.
    front = [(board + block * t, .004 - curl * s) for t, s in wave]
    rear = [(board + block * (1 - t), deep - over - curl * .8 * s) for t, s in wave]
    b.prism(front + rear, over, tall - over, "pages")
    for x in (board / 2, thick - board / 2):
        b.box((x, deep / 2 + .004, tall / 2), (board, deep - .008, tall), finish)
    arc = [(thick * t, .004 - (curl + .0016) * max(0, s) ** .8) for t, s in wave]
    b.prism(arc + [(x, y + .0016) for x, y in reversed(arc)], 0, tall, finish)

    def band(z, h, colour):
        b.grid([[(x, y - .0004, z + dz) for x, y in arc] for dz in (0, h)], colour)
    dark = sum(linear(cover)) < .9
    ink = ("#c2a36a" if dark else "#6d5a48", "cover")
    look = r.random()
    if look < .12:
        band(tall * .66, tall * .15, ("#b9a88a" if dark else "#8f7a66", "cover"))
    elif look < .72:
        for z in (.12, .145, .8, .825):
            band(tall * z, .0016, ink)
    if look > .8:  # a worn foil ornament where a title would sit
        x0, x1 = thick * .36, thick * .64
        y = min(p[1] for p in arc) - .0005
        for z, h in ((.5, .12), (.64, .006), (.2, .012)):
            z *= tall
            b.patch([(x0, y, z), (x1, y, z), (x1, y, z + h * tall), (x0, y, z + h * tall)],
                    [(0, 1, 2, 3)], [(0, 0)] * 4, ink)
    return b.build("Book", matrix=matrix)


def shelf_of_books(x0, x1, front, z, clear, seed, fill=1., spines=SPINES, depth=.21):
    """Pack a shelf in families of similar books, with the odd gap and leaning group."""
    r = rng("shelf", seed)
    x, end = x0 + .004, x0 + (x1 - x0) * fill
    neighbour = run = 0
    while x < end - .02:
        if run == 0:
            run = r.choice((1, 1, 2, 3, 4))
            cover = r.choice(spines)
            tall, deep, thick = clear * r.uniform(.66, .9), depth * r.uniform(.8, 1.1), r.uniform(.02, .046)
        y = front + r.uniform(0, .012)
        progress = (end - x) / (x1 - x0)
        if neighbour and .12 < progress < .9 and r.random() < .03:
            angle = r.uniform(.1, .19)
            x += min(tall, neighbour) * math.sin(angle)
            for _ in range(r.choice((1, 2, 3))):
                if x + thick / math.cos(angle) > x1 - .03:
                    break
                tilt = Matrix.Translation((x, y, z)) @ Matrix.Rotation(-angle, 4, "Y")
                book(thick, deep, tall, r.choice(spines), r.random(), r.random() < .7, tilt)
                x += thick / math.cos(angle) + .0006
            neighbour = run = 0
            x += .006
            continue
        if x + thick > x1 - .003:
            break
        upright = Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.gauss(0, .008), 4, "Z")
        book(thick, deep, tall, cover, r.random(), r.random() < .72, upright)
        x += thick + r.uniform(.0004, .0016)
        neighbour = tall
        run -= 1


def pile(x, y, z, count, seed, spines=SPINES):
    """Books lying flat, spines forward, each turned a little. Returns the height of the top."""
    r = rng("pile", seed)
    length = .25
    for _ in range(count):
        thick = r.uniform(.018, .036)
        lay = (Matrix.Translation((x, y, z)) @ Matrix.Rotation(r.gauss(0, .07), 4, "Z")
               @ Matrix.Translation((-length / 2, -.085, thick)) @ Matrix.Rotation(math.pi / 2, 4, "Y"))
        book(thick, .17, length, r.choice(spines), r.random(), True, lay)
        z += thick + .0004
        length -= r.uniform(.008, .02)
    return z


def mug(glazed="mug"):
    """Straight-sided mug. The handle points to +x."""
    r, h = .043, .098
    wall = [(0, .004), (r - .011, .004), (r - .009, 0), (r - .005, 0), (r - .0015, .005), (r, .012),
            (r + .0005, h * .5), (r, h - .004), (r - .0008, h - .001), (r - .0022, h), (r - .0038, h - .0012),
            (r - .0046, h - .005), (r - .0048, .02), (r - .009, .011), (0, .009)]
    lathe(wall, glazed, name="Mug")
    ear = curve([(r - .003, 0, h * .8), (r + .016, 0, h * .83), (r + .031, 0, h * .66), (r + .03, 0, h * .42),
                 (r + .014, 0, h * .24), (r - .002, 0, h * .22)], 36)
    sweep(ear, [.017, .0125, .012, .0125, .017], [.011, .0085, .008, .0085, .011], glazed, up=(0, 1, 0), square=2.5)
    lathe([(0, h * .8), (r - .0044, h * .8)], ("#4a2c1a", "liquid"), name="Coffee")


def handwriting():
    """Ruled paper with rows of loose strokes. They suggest notes without spelling anything."""
    w, h = 900, 1240
    r = rng("notes")

    def shade(value):
        return [c / 255 for c in bytes.fromhex(value)]
    grey = shade("55525a")
    page = np.ones((h, w, 4), dtype=np.float32)
    page[..., :3] = shade("efe6d8")

    def stroke(x0, y0, dx, dy):
        steps = int(max(abs(dx), abs(dy))) + 1
        for k in range(steps):
            x, y = int(x0 + dx * k / steps), int(y0 + dy * k / steps)
            page[y:y + 8, x:x + 8, :3] = grey
    for row in range(10):
        y = 110 + row * 104
        page[y:y + 2, 70:w - 70, :3] = shade("cfc8be")
        for x in range(80, int(w * .55) if row % 5 == 4 else w - 90, 62):
            for _ in range(r.choice((0, 3, 4, 4, 5))):
                ox, oy = x + r.uniform(0, 34), y + 20 + r.uniform(0, 46)
                if r.random() < .5:
                    stroke(ox, oy, r.uniform(14, 26), r.uniform(-3, 4))
                else:
                    stroke(ox, oy, r.uniform(-10, 10), r.uniform(16, 30))
    img = bpy.data.images.new("Notes", w, h, alpha=False)
    img.pixels.foreach_set(page.ravel())
    img.pack()
    g = Graph("Written page")
    node = g.node("TexImage", {"Vector": g.uv()})
    node.image = img
    g.surface(Base_Color=node.outputs["Color"], Roughness=.9)
    return g.material


def open_notebook(w=.195, d=.27):
    """Two page blocks that rise from the gutter and fall away to loose outer leaves."""
    notes = handwriting()
    box(0, 0, .0016, 2 * w + .012, d + .01, .0032, ("#39465e", "cover"), .001)
    across = [i / 26 for i in range(27)]
    for sign, thick in ((-1, .024), (1, .017)):
        def height(u, lift=0.):
            return (.0035 + thick * (1 - math.exp(-9 * u)) * (1 - .55 * u ** 2.2)
                    + lift * u * u * math.sin(u * 2.4))
        for layer, lift in enumerate((0, .004, .009)):
            leaf = [[(sign * u * (w - layer * .0025), (v / 6 - .5) * d, height(u, lift) + layer * .0005)
                     for v in range(7)] for u in (across if sign > 0 else across[::-1])]
            sheet = Builder()
            sheet.grid(leaf, notes if layer == 2 else "pages", size=(1, 1))
            sheet.build("Page", smooth=80)
        side = Builder()
        for y in (-d / 2, d / 2):
            side.grid([[(sign * u * w, y, z) for z in (.0033, height(u))] for u in across], "pages")
        side.grid([[(sign * w, y, z) for z in (.0033, height(1.))] for y in (-d / 2, d / 2)], "pages")
        side.build("Page edges")


def pencil(length=.175):
    """Lies along x with its point at +x."""
    r, tip = .0036, length / 2
    sweep([(-tip, 0, r), (tip - .02, 0, r)], 2 * r, 2 * r, ("#7b4348", "cover"), square=2.6, sides=6)
    cone = [2 * r, .002, .0006]
    sweep([(tip - .02, 0, r), (tip - .004, 0, r), (tip, 0, r)], cone, cone, ("#cfa877", "cover"), square=2)
    sweep([(tip - .005, 0, r), (tip, 0, r)], [.0026, .0006], [.0026, .0006], "ink", square=2)


def blade(b, start, heading, length, width, droop, finish, twist=0., fold=.22):
    """One leaf that leaves its stalk along `heading` and bends under its own weight."""
    heading = Vector(heading).normalized()
    side = heading.cross(Vector((0, 0, 1))).normalized()
    side = Matrix.Rotation(twist, 3, heading) @ side
    point, aim, rows = Vector(start), heading.copy(), []
    n, m = 14, 8
    for i in range(n + 1):
        t = i / n
        half = width / 2 * max(.015, math.sin(math.pi * min(1, t ** .78)) ** .8 * (1 - .25 * t))
        up = side.cross(aim).normalized()
        edge = .035 * width * math.sin(t * 10 + twist * 9)
        rows.append([point + side * half * v + up * (abs(v) ** 1.3 * half * fold + edge * v * abs(v))
                     for v in (2 * j / m - 1 for j in range(m + 1))])
        point = point + aim * length / n
        aim = (aim - Vector((0, 0, droop / n * (.4 + t)))).normalized()
    b.grid(rows, finish, size=(1, 1))


def flower_pot(r=.155, h=.25):
    """Thrown terracotta with a thick rolled rim, standing in a saucer."""
    foot = .018
    lathe([(0, .004), (r * .86, 0), (r * .95, .004), (r * 1.04, .026), (r * 1.06, .031), (r * 1.02, .032),
           (r * .92, .014), (0, .012)], "terracotta", name="Saucer", wobble=.008)
    body = [(0, foot), (r * .66, foot), (r * .68, foot + .006), (r * .8, h * .45), (r * .9, h * .76), (r * .91, h * .78),
            (r * .995, h * .785), (r, h * .8), (r * 1.015, h * .96), (r * 1.005, h * .99), (r * .97, h),
            (r * .93, h * .99), (r * .9, h * .95), (r * .86, h * .8), (0, h * .8)]
    lathe(body, "terracotta", name="Pot", wobble=.006)
    lathe([(0, h * .9), (r * .4, h * .905), (r * .75, h * .885), (r * .91, h * .88)], "soil", name="Soil", wobble=.09)
    return h * .89


PLANT_STAGES = {  # stems shown, overall size, how far the leaves hang
    "young": (1, .42, .6), "growing": (2, .7, .8), "mature": (4, 1., 1.), "droop": (4, .97, 2.3)}


def potted_plant(height=.78, stage="mature"):
    """Young rubber tree: several stems of different age, leaves spiralling up each one.

    Every stage grows in the same pot, so the plant changes in place as it is cared for.
    """
    stems, grown, hang = PLANT_STAGES[stage]
    height *= grown
    soil = flower_pot()
    r = rng("rubber tree")
    for s, (lean, tall) in enumerate([((.05, -.05), 1.), ((-.14, .02), .8), ((.13, .08), .62), ((-.03, .13), .45)][:stems]):
        if hang > 1:
            lean = (lean[0] * 1.6, lean[1] * 1.6)
        base = Vector((lean[0] * .3, lean[1] * .3, soil - .01))
        top = base + Vector((lean[0] * 1.2, lean[1] * 1.2, height * tall))
        bend = Vector((r.uniform(-.03, .03), r.uniform(-.03, .03), 0))
        stem = curve([base, base.lerp(top, .35) + bend, base.lerp(top, .7) - bend * .6, top], 40)
        sweep(stem, [.013, .007], [.013, .007], ("#6b6048", "cover"), up=(1, 0, 0), square=2, sides=10, name="Stem")
        count = round(4 + 8 * tall)
        for i in range(count):
            t = .2 + .78 * (i / max(1, count - 1)) ** .9
            at = stem[round(t * 40)]
            angle = s * 1.1 + i * 2.4 + r.uniform(-.25, .25)
            young = max(0, t - .72) / .28
            rise = (.25 + .55 * t + .9 * young) / hang
            heading = Vector((math.cos(angle), math.sin(angle), rise)).normalized()
            stalk = at + heading * .045
            sweep([at, at.lerp(stalk, .5) + Vector((0, 0, .004)), stalk], .004, .004, "leaf_light", square=2, sides=6, name="Petiole")
            size = r.uniform(.19, .24) * (1 - .45 * young) * (.82 + .18 * tall) * (.55 + .45 * grown)
            leaf = Builder()
            blade(leaf, stalk, heading, size, size * r.uniform(.56, .66), r.uniform(.9, 1.5) * (1 - .7 * young) * hang,
                  r.choice(("leaf", "leaf_dark", "leaf_dark")) if young < .6 else "leaf_light", r.uniform(-.35, .35))
            leaf.build("Leaf", smooth=180, subdivide=1)


def round_rug(radius=.74):
    """Coiled and stitched jute with one dyed band."""
    coil = .021
    count = int(radius / coil)
    profile = [(0, .012)]
    for i in range(count):
        for k in range(1, 7):
            profile.append(((i + k / 6) * coil, .004 + .0085 * math.sin(math.pi * k / 6) ** .6))
    profile += [(radius + .002, .002), (radius, 0)]
    dyed = (1 + (count - 5) * 6, 1 + (count - 3) * 6)
    bands = [(0, dyed[0], "jute"), (dyed[0], dyed[1], "rust"), (dyed[1], len(profile) - 1, "jute")]
    lathe(profile, "jute", segments=180, name="Rug", wobble=.0035, split=bands)


def paper_lamp(glow=1., throw=0.):
    """Ribbed paper shade on a turned stand, with a bulb inside.

    By day the bulb only lights its own shade. At night it lights the room, and `throw` adds the
    soft spill a paper shade casts across the floor. glow=0 leaves the lamp switched off.
    """
    stand = [(0, 0), (.072, 0), (.078, .004), (.078, .013), (.07, .019), (.03, .024), (.014, .034), (.0105, .06),
             (.0125, .1), (.0105, .14), (.013, .165), (.018, .17), (.0, .172)]
    lathe(stand, "walnut", name="Lamp stand")
    ribs, r, h, z0 = 17, .135, .25, .165
    shade = []
    for i in range(ribs * 6 + 1):
        t = i / (ribs * 6)
        swell = math.sin(math.pi * (.13 + .74 * t)) ** .62
        rib = .0022 * abs(math.sin(math.pi * t * ribs))
        shade.append((r * swell + rib, z0 + h * t))
    b = Builder()
    n = 96
    b.grid([[(q * math.cos(i * math.tau / n), q * math.sin(i * math.tau / n), z) for i in range(n)]
            for q, z in shade], "lamp", closed=True)
    lit = [b.build("Shade", smooth=80)]
    for q, z in (shade[0], shade[-1]):
        ring = [(q * math.cos(i * math.tau / 48), q * math.sin(i * math.tau / 48), z) for i in range(50)]
        lit.append(sweep(ring, .005, .005, "walnut", square=2, sides=8, caps=False, name="Shade ring"))
    for ob in lit:
        ob["lit"] = True  # stays in place to shape the light when the lamp layer itself is hidden
    if not glow:
        return
    centre = world_point((0, 0, z0 + h * .5))
    night = opts.night
    bulb = light.lamp("POINT", centre, (48 if night else 2.2) * glow, (1, .6, .3) if night else (1, .78, .55))
    bulb.data.shadow_soft_size = .045
    if not night:
        own = bulb.light_linking.receiver_collection = bpy.data.collections.new("Lamp shade")
        for ob in lit:
            own.objects.link(ob)
    elif throw:
        light.pool(world_point((0, -.28, .45)), world_point((.12, -2., -.6)), throw, .4)


def scroll(width=.34, height=.84):
    """Hanging scroll using the shipped landscape painting. Hangs against a wall at y=0."""
    art = picture(shipped_art / "wall/landscape.webp")
    u0, u1, v0, v1 = .115, .885, .035, .895
    b = Builder()
    rows = []
    for i in range(25):
        t = i / 24
        y = -.012 - .006 * math.sin(math.pi * t) + .002 * math.sin(9 * t)
        rows.append([(x, y, -height * t) for x in (-width / 2, width / 2)])
    faces, uvs = [], []
    for i in range(24):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        top, low = v1 + (v0 - v1) * i / 24, v1 + (v0 - v1) * (i + 1) / 24
        uvs += [(u0, top), (u0, low), (u1, low), (u1, top)]
    b.patch([p for row in rows for p in row], faces, uvs, art)
    b.build("Painting", smooth=180)
    for z, r in ((.004, .009), (-height - .004, .0125)):
        reach = width / 2 + .012
        sweep([(-reach, -.014, z), (reach, -.014, z)], 2 * r, 2 * r, "endgrain", square=2, name="Roller")
        for sign in (-1, 1):
            sweep([(sign * reach, -.014, z), (sign * (reach + .016), -.014, z)], 2.5 * r, 2.5 * r, "endgrain", square=2,
                  name="Knob")
    for sign in (-1, 1):
        sweep([(sign * width * .28, -.014, .01), (0, -.008, .085)], .0025, .0025, ("#6b4a38", "cover"), square=2, sides=6,
              name="Cord")
    sweep([(0, 0, .085), (0, -.014, .087)], .006, .006, "brass", square=2, sides=10, name="Nail")


def bud_vase():
    """Small celadon bottle for an empty corner of a shelf."""
    outline = curve([(.02, 0), (.034, .012), (.045, .045), (.038, .08), (.014, .115), (.011, .14), (.018, .158)], 40)
    profile = [(0, .003), *((p.x, p.y) for p in outline), (.0155, .159), (.009, .14), (.0, .12)]
    lathe(profile, "celadon", name="Bud vase")


def teacup(fill=.74):
    """Foot ring, rounded bowl and an everted lip over a hollow glazed inside."""
    outer = curve([(.0205, .0065), (.031, .013), (.0385, .028), (.041, .043), (.0455, .0565)], 22)
    inner = curve([(.0432, .0565), (.0385, .043), (.036, .029), (.028, .0165), (.012, .0115), (.0001, .011)], 22)
    profile = [(0, .0035), (.0165, .0035), (.0175, 0), (.0202, 0), (.0208, .004), *((p.x, p.y) for p in outer),
               (.0451, .0578), (.0442, .0579), *((p.x, p.y) for p in inner)]
    lathe(profile, "celadon", name="Teacup", wobble=.006)
    level = .0115 + .045 * fill
    radius = max(p.x for p in inner if p.y <= level) + .0002
    lathe([(0, level), (radius - .0012, level), (radius, level + .0006)], ("#6b3d12", "liquid"), name="Tea")


def teapot():
    """Squat celadon pot. The spout points to -x and the handle to +x."""
    body = curve([(.041, .006), (.06, .016), (.0795, .042), (.0835, .066), (.074, .092), (.054, .108), (.043, .1125)], 48)
    profile = [(0, .004), (.034, .004), (.0355, 0), (.0395, 0), (.0405, .004), *((p.x, p.y) for p in body),
               (.0425, .1155), (.041, .1165), (.0385, .1155), (.0375, .106), (0, .104)]
    lathe(profile, "celadon", name="Teapot", wobble=.003)
    dome = curve([(.0445, .1172), (.041, .1215), (.029, .128), (.014, .1325), (.0078, .135)], 24)
    knob = curve([(.0062, .1375), (.0066, .1405), (.0118, .1455), (.013, .151), (.0098, .1562), (.0001, .158)], 20)
    lid = [(0, .112), (.037, .112), (.0375, .1168), (.0442, .1166), *((p.x, p.y) for p in dome), *((p.x, p.y) for p in knob)]
    lathe(lid, "celadon", name="Lid")

    path = curve([(-.066, 0, .046), (-.089, 0, .054), (-.106, 0, .078), (-.117, 0, .103), (-.129, 0, .1165)], 36)
    girth = [.041, .03, .0215, .0175, .0165]
    outer = tube(path, girth, girth, up=(0, 1, 0), sides=32)
    bore = tube(path, [g - .0055 for g in girth], [g - .0055 for g in girth], up=(0, 1, 0), sides=32)
    b = Builder()
    b.grid([*outer, *bore[:16:-1]], "celadon", closed=True)  # over the lip and back down inside
    b.build("Spout", smooth=70)
    ear = curve([(.052, 0, .088), (.072, 0, .099), (.096, 0, .1075), (.119, 0, .1), (.1245, 0, .076), (.111, 0, .051),
                 (.086, 0, .0385), (.064, 0, .036)], 52)
    sweep(ear, [.0185, .0135, .0125, .0125, .0135, .0185], [.0125, .0088, .0082, .0082, .0088, .0125], "celadon",
          up=(0, 1, 0), square=2.3, sides=24, name="Handle")


def tea_tray(width=.59, depth=.36):
    """Slatted draining tray in a jointed frame."""
    box(0, 0, .009, width - .03, depth - .03, .01, "endgrain", .001)
    for sign in (-1, 1):
        box(0, sign * (depth / 2 - .01), .022, width, .02, .038, "walnut", .0022)
        box(sign * (width / 2 - .01), 0, .022, .02, depth - .0405, .038, "walnut", .0022)
        box(sign * (width / 2 - .07), 0, .0025, .02, depth - .04, .005, "endgrain", .001)
    inner, count = depth - .042, 9
    pitch = inner / count
    for i in range(count):
        box(0, -inner / 2 + (i + .5) * pitch, .0285, width - .041, pitch - .0032, .009, "walnut", .0014)


def tea_set():
    """Grandma's tray: a pot and six cups, set out by hand rather than by ruler."""
    tea_tray()
    r = rng("grandma")
    with place(.0, .062, .033, turn=.32):
        teapot()
    for x, y in ((-.222, .085), (.224, .078), (-.215, -.1), (-.075, -.112), (.068, -.104), (.208, -.108)):
        with place(x + r.gauss(0, .004), y + r.gauss(0, .004), .033, turn=r.uniform(0, 6)):
            teacup(r.uniform(.62, .8))
