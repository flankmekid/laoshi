"""Extra room items for customisation: alternative desks, seats, bedding, rugs, plants, lamps,
decorations and books. Each builds around its own floor- or surface-centre origin, front to -y,
in the same materials and joinery as the starter furniture.
"""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from furniture import boards, single_bed
from geo import Builder, box, curve, cushion, lathe, rng, sweep
import light
from props import SPINES, blade, book, flower_pot, pile, teacup
from stage import opts, place, world_point
from style import Graph, leaf, linear, picture, shipped_art, wood

TEXTURES = Path(__file__).resolve().parents[2] / "production/experimental/textures"
_timber = {}


def timber(hex_, figure=.8, rough=.42):
    """Grained wood in any colour, for pieces that are not walnut."""
    if hex_ not in _timber:
        g = Graph(f"Timber {hex_}")
        wood(g, linear(hex_), figure, rough)
        _timber[hex_] = g.material
    return _timber[hex_]


def foliage(hex_):
    """Leaf shader in any green, for variegated or yellowing leaves."""
    if hex_ not in _timber:
        g = Graph(f"Leaf {hex_}")
        leaf(g, linear(hex_))
        _timber[hex_] = g.material
    return _timber[hex_]


OAK, ROSEWOOD, BAMBOO = "b8976f", "5a3a2c", "c9b27c"


# ---------------------------------------------------------------- desks

def desk_minimal(width=1.66, depth=.66, height=.8):
    """Pale oak slab on a black steel sled frame. Same top height and footprint as the starter desk."""
    top = .028
    boards(-width / 2, width / 2, 0, height - top / 2, depth, top, timber(OAK, .7, .38), 4, "minimal")
    steel = ("#2b2e30", "cover")
    for sign in (-1, 1):
        x = sign * (width / 2 - .09)
        for y in (-depth / 2 + .06, depth / 2 - .06):
            box(x, y, (height - top) / 2, .024, .024, height - top, steel, .004)
        box(x, 0, .012, .024, depth - .12, .024, steel, .004)
        box(x, 0, height - top - .012, .024, depth - .12, .024, steel, .004)
    box(0, depth / 2 - .06, height - top - .05, width - .18, .02, .06, steel, .004)
    box(0, -.05, height - top - .028, .72, .42, .024, timber(OAK, .7, .38), .003)  # shallow drawer box
    box(0, -.262, height - top - .028, .72, .012, .03, timber(OAK, .7, .38), .002)


def desk_traditional(width=1.66, depth=.66, height=.8):
    """Recessed-leg table with everted ends, beaded aprons, carved spandrels and openwork end panels."""
    top = .04
    boards(-width / 2 + .05, width / 2 - .05, 0, height - top / 2, depth, top, "walnut", 5, "ming")
    for sign in (-1, 1):  # the everted flanges curl up at each end
        end = sign * (width / 2 - .05)
        path = curve([(end - sign * .02, 0, height - top / 2), (end + sign * .03, 0, height - top / 2 + .004),
                      (end + sign * .06, 0, height + .028)], 10)
        b = Builder()
        b.grid([[p + Vector((0, y, 0)) for p in path] for y in (-depth / 2, depth / 2)], "walnut")
        b.grid([[p + Vector((0, y, -top * .9)) for p in path] for y in (-depth / 2, depth / 2)], "walnut")
        b.build("Everted end", bevel=.002)
        b = Builder()
        for y in (-depth / 2, depth / 2):
            b.grid([[p + Vector((0, y, 0)) for p in path], [p + Vector((0, y, -top * .9)) for p in path]], "walnut")
        b.grid([[p for p in path], [p + Vector((0, 0, 0)) for p in path]], "walnut")
        b.build("Everted cheek")
    inset = .2
    under = height - top
    for sign in (-1, 1):
        x = sign * (width / 2 - inset)
        for y in (-depth / 2 + .07, depth / 2 - .07):
            sweep([(x + sign * .02, y * 1.04, 0), (x, y, under)], [.044, .036], [.044, .036], "walnut",
                  square=2, sides=24, name="Leg")
        for z in (.12, .2):
            box(x, 0, z, .028, depth - .14, .034, "walnut", .004)
        frame = Builder()  # an openwork panel between the stretchers and the apron
        for y0, y1, z0, z1 in ((-.2, -.12, .26, .62), (.12, .2, .26, .62), (-.12, .12, .26, .3), (-.12, .12, .58, .62)):
            frame.box(((y0 + y1) / 2, 0, (z0 + z1) / 2), (y1 - y0, .02, z1 - z0), "walnut")
        frame.box((0, 0, .44), (.04, .016, .28), "walnut")
        frame.build("End panel", bevel=.002, matrix=_panel_matrix(x))
    apron = .075
    for y in (-depth / 2 + .02, depth / 2 - .02):
        box(0, y, under - apron / 2, width - .3, .022, apron, "walnut", .003)
        sweep([(-(width - .32) / 2, y - .012 * (1 if y < 0 else -1), under - apron + .004),
               ((width - .32) / 2, y - .012 * (1 if y < 0 else -1), under - apron + .004)], .008, .008, "walnut",
              square=2, sides=8, name="Bead")
        for sign in (-1, 1):  # cloud-head spandrels where the legs meet the apron
            x = sign * (width / 2 - inset - .055)
            outline = [(0, 0), (.1, 0), (.085, -.02), (.06, -.04), (.03, -.05), (.012, -.075), (0, -.09)]
            pts = [(x + sign * -u, y, under - apron + v) for u, v in outline]
            b = Builder()
            b.grid([[Vector(p) + Vector((0, d, 0)) for p in pts] for d in (-.009, .009)], "walnut")
            b.fan([Vector(p) + Vector((0, -.009, 0)) for p in pts], "walnut", flip=True)
            b.fan([Vector(p) + Vector((0, .009, 0)) for p in pts], "walnut")
            b.build("Spandrel")


def _panel_matrix(x):
    from mathutils import Matrix
    return Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, "Z")


# ---------------------------------------------------------------- seats

def chair_upholstered(fabric="slate"):
    """Small tub chair for a desk: tapered walnut legs, a stuffed seat and a curved padded back."""
    seat = .45
    for sx in (-1, 1):
        for sy in (-1, 1):
            sweep([(sx * .2, sy * .19, 0), (sx * .175, sy * .17, seat - .06)], [.024, .036], [.024, .036], "walnut",
                  square=2, sides=16, name="Leg")
    box(0, 0, seat - .07, .4, .38, .05, "walnut", .004)
    cushion(.47, .45, .09, fabric, (0, .0, seat - .045), seed="tub seat", plump=.32, pinch=.02, flat_base=True,
            piping=.006, crease=.003)
    b = Builder()
    rows = []
    for k in range(9):  # the back wraps round the seat as a band
        z = seat + .02 + .32 * k / 8
        spread = .26 + .035 * math.sin(math.pi * k / 8)
        rows.append([(spread * math.cos(a), .03 - .21 * math.sin(a), z)
                     for a in (math.pi * (.08 + .84 * j / 30) for j in range(31))])
    inner = [[(x * .86, (y - .03) * .84 + .03, z) for x, y, z in row] for row in rows]
    b.grid(rows, fabric)
    b.grid([*reversed(inner)], fabric)
    b.grid([rows[-1], inner[-1]], fabric)
    for j in (0, 30):
        b.grid([[r[j] for r in rows], [r[j] for r in inner]], fabric)
    b.build("Chair back", smooth=180, subdivide=2)


def chair_wooden():
    """Yoke-back side chair: round posts, a sweeping crest, an S-curved splat and a woven seat panel."""
    seat, w, d = .46, .46, .4
    for sx in (-1, 1):
        sweep([(sx * w / 2 * .96, d / 2 * .98, 0), (sx * (w / 2 - .02), d / 2 - .02, seat)], .034, .034, "walnut",
              square=2, sides=20, name="Front leg")
        post = curve([(sx * w / 2 * .96, -d / 2 * .98, 0), (sx * (w / 2 - .02), -d / 2 + .02, seat),
                      (sx * (w / 2 - .035), -d / 2 - .01, .8), (sx * (w / 2 - .05), -d / 2 - .03, 1.0)], 30)
        sweep(post, .032, .032, "walnut", square=2, sides=20, name="Back post")
        for z, y in ((.16, 0), (.08, 0)):
            box(sx * (w / 2 - .02), y, z, .02, d - .04, .024, "walnut", .004)
    crest = curve([(-w / 2 - .06, -d / 2 - .05, 1.02), (-w / 4, -d / 2 - .04, 1.0), (0, -d / 2 - .055, 1.005),
                   (w / 4, -d / 2 - .04, 1.0), (w / 2 + .06, -d / 2 - .05, 1.02)], 40)
    sweep(crest, [.03, .045, .05, .045, .03], [.036, .04, .042, .04, .036], "walnut", up=(0, 1, 0), square=3,
          name="Crest")
    splat = curve([(0, -d / 2 + .01, seat + .01), (0, -d / 2 - .02, .62), (0, -d / 2, .8), (0, -d / 2 - .04, .99)], 30)
    sweep(splat, .012, [.13, .1, .11, .12], "walnut", up=(1, 0, 0), square=6, name="Splat")
    for y in (-d / 2 + .02, d / 2 - .02):
        box(0, y, seat - .02, w - .04, .03, .045, "walnut", .004)
    for x in (-w / 2 + .02, w / 2 - .02):
        box(x, 0, seat - .02, .03, d - .04, .045, "walnut", .004)
    box(0, 0, seat - .01, w - .07, d - .07, .012, ("#b59a6e", "fabric"), .001)  # rush weave
    box(0, d / 2 - .02, seat - .07, w - .06, .018, .05, "walnut", .003)  # front apron


# ---------------------------------------------------------------- bedding and rugs

def bed_navy():
    single_bed("navy")


def bed_cream():
    single_bed(("#ddd2bf", "fabric"))


def flat_rug(w, d, image, fringe=False):
    """A rectangular rug, its pattern from a generated texture, the edges slightly rolled."""
    b = Builder()
    n, m = 40, 26
    rows = []
    for i in range(n + 1):
        y = -d / 2 + d * i / n
        rows.append([(-w / 2 + w * j / m, y, .006 - .003 * (abs(2 * j / m - 1) ** 8 + abs(2 * i / n - 1) ** 8))
                     for j in range(m + 1)])
    faces, uvs, verts = [], [], [p for r in rows for p in r]
    for i in range(n):
        for j in range(m):
            faces.append((i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j))
            uvs += [(j / m, i / n), ((j + 1) / m, i / n), ((j + 1) / m, (i + 1) / n), (j / m, (i + 1) / n)]
    art = picture(TEXTURES / image)
    b.patch(verts, faces, uvs, art)
    b.build("Rug", smooth=180)
    box(0, 0, .002, w, d, .004, ("#4a4238", "fabric"), .001)
    if fringe:
        r = rng("fringe", image)
        for side in (-1, 1):
            for k in range(70):
                x = -w / 2 + .01 + (w - .02) * k / 69
                sweep([(x, side * d / 2, .004), (x + r.uniform(-.006, .006), side * (d / 2 + .045), .001)], .004, .003,
                      ("#d6c9ae", "fabric"), square=2, sides=5, caps=False, name="Fringe")


def rug_patterned():
    flat_rug(2.1, 1.35, "rug_fret.png")


def rug_woven():
    flat_rug(1.9, 1.2, "rug_weave.png", fringe=True)


# ---------------------------------------------------------------- plants

def plant_stand(height=.42, top=.34, finish="walnut"):
    box(0, 0, height - .015, top, top, .03, finish, .004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(sx * (top / 2 - .03), sy * (top / 2 - .03), (height - .03) / 2, .03, .03, height - .03, finish, .004)
    for z in (.08,):
        for sign in (-1, 1):
            box(sign * (top / 2 - .03), 0, z, .02, top - .06, .02, finish, .003)
            box(0, sign * (top / 2 - .03), z, top - .06, .02, .02, finish, .003)
    return height


def pothos():
    """Golden pothos on a walnut stand, its vines trailing over the pot and down the legs."""
    with place(0, 0, plant_stand()):
        soil = flower_pot(.13, .19)
        r = rng("pothos")
        for v in range(14):
            angle = v * 2.4 + r.uniform(-.3, .3)
            out = Vector((math.cos(angle), math.sin(angle), 0))
            reach = r.uniform(.3, .75)
            points = [Vector((0, 0, soil)) + out * .04, out * .14 + Vector((0, 0, soil + .05)),
                      out * .2 + Vector((0, 0, soil - .04)), out * .24 + Vector((0, 0, soil - reach * .6)),
                      out * (.25 + reach * .1) + Vector((0, 0, soil - reach))]
            if v % 3 == 0:  # some stand up instead of trailing
                points = [Vector((0, 0, soil)), out * .05 + Vector((0, 0, soil + .12)), out * .12 + Vector((0, 0, soil + .22))]
            vine = curve(points, 30)
            sweep(vine, .005, .005, "leaf_light", square=2, sides=6, name="Vine")
            leaves = Builder()
            for k in range(2, 31, 2):
                at = vine[k]
                side = Vector((math.cos(angle + k), math.sin(angle + k), .35)).normalized()
                size = r.uniform(.085, .12)
                blade(leaves, at, side, size, size * .8, .5, r.choice(("leaf", "leaf_light", foliage("9aa25a"))),
                      r.uniform(-.4, .4), .12)
            leaves.build("Leaf", smooth=180)


def bonsai():
    """Juniper bonsai in a shallow glazed tray on a low rosewood stand."""
    rose = timber(ROSEWOOD, .9, .38)
    with place(0, 0, 0):
        box(0, 0, .5, .44, .3, .03, rose, .004)
        for sx in (-1, 1):
            sweep([(sx * .2, -.13, 0), (sx * .19, -.12, .485)], .026, .026, rose, square=2, sides=12, name="Leg")
            sweep([(sx * .2, .13, 0), (sx * .19, .12, .485)], .026, .026, rose, square=2, sides=12, name="Leg")
        box(0, 0, .1, .38, .24, .016, rose, .003)
    with place(0, 0, .515):
        b = Builder()
        b.prism([(-.17, -.11), (.17, -.11), (.17, .11), (-.17, .11)], 0, .06, ("#3d5260", "cover"))
        b.build("Tray", bevel=.006)
        box(0, 0, .058, .32, .2, .006, "soil", 0)
        trunk = curve([(-.05, 0, .06), (-.02, .01, .14), (-.08, -.01, .22), (.02, 0, .3), (.08, .01, .36)], 40)
        sweep(trunk, [.034, .026, .02, .014, .008], [.034, .026, .02, .014, .008], ("#6b5a48", "cover"),
              square=2, sides=14, name="Trunk")
        r = rng("bonsai")
        pads = [(-.12, -.02, .22, .1), (.04, .02, .3, .11), (.13, 0, .36, .08), (-.02, -.03, .4, .07)]
        for x, y, z, size in pads:
            sweep([trunk[int(min(39, max(0, (z - .06) / .3 * 39)))], (x, y, z)], .007, .007, ("#6b5a48", "cover"),
                  square=2, sides=8, name="Branch")
            leaves = Builder()
            for _ in range(60):
                at = Vector((x + r.gauss(0, size * .45), y + r.gauss(0, size * .35), z + abs(r.gauss(0, size * .12))))
                heading = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.3, 1)))
                blade(leaves, at, heading, .03, .018, .2, r.choice(("leaf_dark", "leaf_dark", "leaf")), r.uniform(-1, 1))
            leaves.build("Leaf", smooth=180)


def bamboo():
    """Lucky-bamboo grove in a tall glazed planter: jointed culms with narrow leaves."""
    b = Builder()
    b.prism([(-.15, -.15), (.15, -.15), (.15, .15), (-.15, .15)], 0, .44, ("#e0ddd2", "cover"))
    b.build("Planter", bevel=.008)
    box(0, 0, .43, .28, .28, .01, "soil", 0)
    r = rng("bamboo")
    for c in range(9):
        x, y = r.uniform(-.1, .1), r.uniform(-.1, .1)
        tall = r.uniform(.8, 1.45)
        lean = Vector((r.uniform(-.06, .06), r.uniform(-.06, .06), 0))
        base = Vector((x, y, .43))
        top = base + lean + Vector((0, 0, tall))
        nodes = 5 + c % 3
        for k in range(nodes):  # culm sections with a swollen node between them
            a, z = base.lerp(top, k / nodes), base.lerp(top, (k + 1) / nodes)
            sweep([a, z], .03, .03, ("#9aa35c", "cover"), square=2, sides=14, name="Culm")
            sweep([z - Vector((0, 0, .007)), z + Vector((0, 0, .007))], .036, .036, ("#b9b07a", "cover"), square=2,
                  sides=14, name="Node")
        leaves = Builder()
        for k in range(nodes // 3, nodes):
            at = base.lerp(top, (k + 1) / nodes)
            for _ in range(8 if k < nodes - 1 else 12):
                angle = r.uniform(0, math.tau)
                heading = Vector((math.cos(angle), math.sin(angle), r.uniform(-.1, .5)))
                blade(leaves, at, heading, r.uniform(.16, .24), .034, .6, r.choice(("leaf", "leaf_light")), r.uniform(-.3, .3), .1)
        leaves.build("Leaf", smooth=180)


# ---------------------------------------------------------------- lamps

def _bulb(lit, at, day_energy=2.2, night_energy=48, throw=0., aim=(0, -2., -.6)):
    for ob in lit:
        ob["lit"] = True
    bulb = light.lamp("POINT", world_point(at), night_energy if opts.night else day_energy,
                      (1, .6, .3) if opts.night else (1, .78, .55))
    bulb.data.shadow_soft_size = .04
    if not opts.night:
        own = bulb.light_linking.receiver_collection = bpy.data.collections.new("Lamp shade")
        for ob in lit:
            own.objects.link(ob)
    elif throw:
        light.pool(world_point((at[0], at[1] - .28, at[2] - .1)), world_point(aim), throw, .4)


def lantern(throw=26):
    """Square table lantern: a walnut frame with paper panels and a lattice top."""
    h, w = .36, .18
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(sx * w / 2, sy * w / 2, h / 2 + .03, .014, .014, h, "walnut", .002)
    for z in (.03, h + .03):
        for sign in (-1, 1):
            box(0, sign * w / 2, z, w + .014, .014, .014, "walnut", .002)
            box(sign * w / 2, 0, z, .014, w + .014, .014, "walnut", .002)
    box(0, 0, .012, w + .05, w + .05, .024, "walnut", .003)
    lit = []
    for k, (dx, dy, rot) in enumerate(((0, -1, 0), (0, 1, 0), (-1, 0, math.pi / 2), (1, 0, math.pi / 2))):
        panel = box(dx * (w / 2 - .002), dy * (w / 2 - .002), h / 2 + .03, w - .012, .002, h - .016, "lamp", 0,
                    rot=(0, 0, rot))
        panel.name = "Shade"  # the glow mask finds lit paper by this name
        lit.append(panel)
    for z in (.15, .27):  # thin glazing bars across the paper
        for sign in (-1, 1):
            box(0, sign * (w / 2 + .002), z, w, .006, .006, "walnut", .001)
            box(sign * (w / 2 + .002), 0, z, .006, w, .006, "walnut", .001)
    box(0, 0, h + .045, w + .03, w + .03, .016, "walnut", .003)
    sweep([(0, 0, h + .05), (0, 0, h + .11)], .016, .016, "walnut", square=2, sides=12, name="Finial", up=(1, 0, 0))
    _bulb(lit, (0, 0, .2), throw=throw)


def lamp_modern(throw=22):
    """Articulated desk lamp: weighted base, two arms, a cone shade looking down at the desk."""
    ink = ("#3e4a44", "cover")  # dark green enamel
    lathe([(0, 0), (.085, 0), (.09, .006), (.088, .024), (.066, .03), (0, .032)], ink, name="Lamp base")
    elbow = Vector((.05, .08, .44))
    head = Vector((-.05, -.22, .6))
    sweep([(0, 0, .03), elbow], .013, .013, ink, square=2, sides=12, name="Arm")
    sweep([elbow, head], .011, .011, ink, square=2, sides=12, name="Arm")
    for p in (Vector((0, 0, .03)), elbow):
        sweep([p - Vector((.012, 0, 0)), p + Vector((.012, 0, 0))], .024, .024, "brass", square=2, sides=14, name="Joint")
    axis = Vector((-.02, -.08, -1)).normalized()
    b = Builder()
    rings = [(.026, 0), (.036, .025), (.085, .13), (.089, .136)]
    side = axis.cross(Vector((1, 0, 0))).normalized()
    up = axis.cross(side)
    b.grid([[head + axis * z + (side * math.cos(a) + up * math.sin(a)) * r for a in
             (i * math.tau / 40 for i in range(40))] for r, z in rings], ink, closed=True)
    b.build("Cone shade", smooth=70)
    inner = Builder()
    inner.grid([[head + axis * (z - .002) + (side * math.cos(a) + up * math.sin(a)) * (r - .002) for a in
                 (i * math.tau / 40 for i in range(40))] for r, z in rings[1:3]], "lamp", closed=True)
    lit = [inner.build("Shade", smooth=70)]
    _bulb(lit, tuple(head + axis * .05), 1.2, 30, throw, aim=(0, -.6, -1.4))


# ---------------------------------------------------------------- decorations

def photo_frame():
    """A walnut frame on a strut, with a photograph from the player's first week."""
    w, h = .16, .21
    with place(0, 0, 0, turn=0):
        tilt = .2
        from mathutils import Matrix
        b = Builder()
        for x0, x1, z0, z1 in ((-w / 2, w / 2, 0, .02), (-w / 2, w / 2, h - .02, h), (-w / 2, -w / 2 + .02, 0, h),
                               (w / 2 - .02, w / 2, 0, h)):
            b.box(((x0 + x1) / 2, 0, (z0 + z1) / 2), (x1 - x0, .018, z1 - z0), "walnut")
        lean = Matrix.Rotation(-tilt, 4, "X")
        b.build("Frame", bevel=.002, matrix=lean)
        art = picture(TEXTURES / "photo.png")
        p = Builder()
        p.patch([lean @ Vector(v) for v in ((-w / 2 + .02, -.004, .02), (w / 2 - .02, -.004, .02),
                                           (w / 2 - .02, -.004, h - .02), (-w / 2 + .02, -.004, h - .02))],
                [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)], art)
        p.build("Photograph", smooth=180)
        sweep([(0, .01, h * .6), (0, .09, 0)], .012, .004, "walnut", square=2, name="Strut")


def calligraphy(width=.38, height=.84):
    """Hanging scroll with the shipped calligraphy, mounted like the landscape scroll."""
    art = picture(shipped_art / "wall/calligraphy.webp")
    u0, u1, v0, v1 = .118, .882, .065, .885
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
            sweep([(sign * reach, -.014, z), (sign * (reach + .016), -.014, z)], 2.5 * r, 2.5 * r, "endgrain",
                  square=2, name="Knob")
    for sign in (-1, 1):
        sweep([(sign * width * .28, -.014, .01), (0, -.008, .085)], .0025, .0025, ("#6b4a38", "cover"), square=2,
              sides=6, name="Cord")
    sweep([(0, 0, .085), (0, -.014, .087)], .006, .006, "brass", square=2, sides=10, name="Nail")


def vase():
    """Celadon meiping vase holding a dry plum branch."""
    outline = curve([(.035, 0), (.05, .02), (.085, .1), (.09, .16), (.07, .23), (.03, .28), (.022, .3), (.03, .315)], 60)
    lathe([(0, .004), *((p.x, p.y) for p in outline), (.026, .316), (.018, .3), (0, .28)], "celadon", name="Vase",
          wobble=.004)
    r = rng("plum")
    twigs = [[(0, 0, .28), (.02, 0, .42), (-.03, .01, .55), (.01, -.01, .66)],
             [(.0, 0, .4), (.09, -.02, .5), (.16, -.02, .58)],
             [(-.02, .01, .5), (-.1, .02, .58), (-.14, .02, .66)]]
    for k, pts in enumerate(twigs):
        path = curve(pts, 20)
        sweep(path, [.009 - k * .002, .003], [.009 - k * .002, .003], ("#4e3d33", "cover"), square=2, sides=8,
              name="Branch")
        for p in path[4::3]:  # small plum blossoms
            lathe([(0, 0), (.011, .002), (.012, .005), (0, .004)], ("#e9c9cc", "cover"),
                  at=tuple(p + Vector([r.gauss(0, .006) for _ in range(3)])), segments=10, name="Blossom")


# ---------------------------------------------------------------- books

def textbooks():
    """A stack of four thick course books, the top one open at a vocabulary list."""
    pile(0, 0, 0, 4, "textbooks", ["#c75b4a", "#4a6d8c", "#d9a441", "#5c8a6b"])


def novels():
    """A row of paperbacks between two walnut bookends."""
    r = rng("novels")
    x = -.13
    for sign in (-1, 1):
        box(sign * .15, 0, .09, .014, .12, .18, "walnut", .003)
        box(sign * .135, 0, .006, .044, .12, .012, "walnut", .002)
    while x < .13:
        thick = r.uniform(.018, .03)
        from mathutils import Matrix
        book(thick, .11, r.uniform(.17, .19), r.choice(SPINES), r.random(), False,
             Matrix.Translation((x, -.055, .0)))
        x += thick + .001


def dictionaries():
    """Two thick dictionaries standing, a third lying open in front."""
    from mathutils import Matrix
    for k, (colour, thick) in enumerate((("#8c3b34", .07), ("#2f4f6b", .06))):
        book(thick, .17, .24, colour, k, True, Matrix.Translation((-.08 + k * .075, -.04, 0)))
    pile(.05, -.06, 0, 1, "dictionary", ["#c9a64c"])


# ---------------------------------------------------------------- textiles

def curtain(width=.42, drop=1.82):
    """Linen curtain panel gathered in soft pleats, hanging from rings. Origin at the rod, centre."""
    b = Builder()
    rows = []
    for i in range(30):
        z = -drop * i / 29
        flare = 1 + .18 * (i / 29) ** 2
        rows.append([(x * flare * width / 2, -.05 - .028 * math.sin(x * 7.5 * math.pi) * (1 + .3 * i / 29) - .012 * i / 29,
                      z - .01 * math.cos(x * 3)) for x in (j / 60 * 2 - 1 for j in range(61))])
    b.grid(rows, "linen")
    b.build("Curtain", smooth=180, subdivide=1)
    for k in range(9):
        x = (k / 8 - .5) * width
        lathe([(.012, -.004), (.016, 0), (.012, .004)], "brass", at=(x, -.05, .02), segments=12, name="Ring")


CATALOG = json.loads((Path(__file__).with_suffix(".json")).read_text(encoding="utf-8"))
ITEMS = {item: (globals()[item], spec["category"], spec["sockets"]) for item, spec in CATALOG.items()
         if spec["category"] != "curtain"}
