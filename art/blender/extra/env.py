"""Shared pieces for the future story environments: open air, interiors, and furniture that recurs."""
import math

import bpy
from mathutils import Vector

from geo import Builder, box, curve, lathe, panel, rng, sweep
import light
from stage import place, scene
from style import Graph, linear


def sky(top, horizon, strength=1.2, size=(600, 400), y=110, side=False):
    """A gradient backdrop across y (or, with side=True, across x at that distance).

    The gradient follows height in metres, so overlapping panels meet without a seam and an
    upward camera still sees sky."""
    g = Graph(f"Sky {top}")
    rise = g.node("SeparateXYZ", {0: g.world()}).outputs[2]
    glow = g.node("Emission", {"Color": g.mix(g.remap(rise, 0, 60), linear(horizon), linear(top)), "Strength": strength})
    g.set(g.output, "Surface", glow.outputs[0])
    w, h = size
    corners = [(-w / 2, y, -6), (w / 2, y, -6), (w / 2, y, h), (-w / 2, y, h)]
    if side:
        corners = [(y, x, z) for x, _, z in corners]
    panel(corners, g.material, "Sky")


def outdoors(sun_energy=3.2, sun_colour=(1, .95, .86), sun_rot=(14, 22, 0), world=(.85, (.86, .9, .96)), angle=2.5):
    light.world(world[0], world[1])
    sun = light.lamp("SUN", (0, 0, 20), sun_energy, sun_colour)
    sun.rotation_euler = tuple(math.radians(a) for a in sun_rot)
    sun.data.angle = math.radians(angle)
    finish_look()
    return sun


def finish_look():
    scene.render.film_transparent = False
    scene.view_settings.look = "AgX - Base Contrast"


def room_box(x0, x1, y0, y1, height, wall=("#ddd6ca", "cover"), floor="plank", ceiling=("#e8e2d8", "cover"),
             openings=()):
    """Floor, ceiling and four walls facing in. `openings` cut the back wall: (x0, x1, z0, z1)."""
    box((x0 + x1) / 2, (y0 + y1) / 2, -.02, x1 - x0, y1 - y0, .04, floor, 0)
    box((x0 + x1) / 2, (y0 + y1) / 2, height + .02, x1 - x0, y1 - y0, .04, ceiling, 0)
    box(x0 - .05, (y0 + y1) / 2, height / 2, .1, y1 - y0, height, wall, 0)
    box(x1 + .05, (y0 + y1) / 2, height / 2, .1, y1 - y0, height, wall, 0)
    box((x0 + x1) / 2, y0 - .05, height / 2, x1 - x0, .1, height, wall, 0)
    edges = [x0]
    for a, b, z0, z1 in sorted(openings):
        box((edges[-1] + a) / 2, y1 + .05, height / 2, a - edges[-1], .1, height, wall, 0)
        box((a + b) / 2, y1 + .05, z0 / 2, b - a, .1, z0, wall, 0)
        box((a + b) / 2, y1 + .05, (z1 + height) / 2, b - a, .1, height - z1, wall, 0)
        edges.append(b)
    box((edges[-1] + x1) / 2, y1 + .05, height / 2, x1 - edges[-1], .1, height, wall, 0)


def lattice(x0, x1, z0, z1, y, cell=.12, bar=.018, finish="walnut", paper=None):
    """Timber lattice in an opening, optionally backed with glowing paper."""
    box((x0 + x1) / 2, y, z0, x1 - x0, .05, .05, finish, .004)
    box((x0 + x1) / 2, y, z1, x1 - x0, .05, .05, finish, .004)
    box(x0, y, (z0 + z1) / 2, .05, .05, z1 - z0, finish, .004)
    box(x1, y, (z0 + z1) / 2, .05, .05, z1 - z0, finish, .004)
    nx, nz = max(1, int((x1 - x0) / cell)), max(1, int((z1 - z0) / cell))
    for i in range(1, nx):
        box(x0 + (x1 - x0) * i / nx, y, (z0 + z1) / 2, bar, bar, z1 - z0, finish, .002)
    for k in range(1, nz):
        box((x0 + x1) / 2, y, z0 + (z1 - z0) * k / nz, x1 - x0, bar, bar, finish, .002)
    if paper:
        g = Graph(f"Paper {paper}")
        g.set(g.output, "Surface", g.node("Emission", {"Color": linear(paper), "Strength": 1.6}).outputs[0])
        panel([(x0, y + .02, z0), (x1, y + .02, z0), (x1, y + .02, z1), (x0, y + .02, z1)], g.material, "Paper")


def square_table(w=.8, h=.76, finish="walnut"):
    box(0, 0, h - .02, w, w, .04, finish, .004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(sx * (w / 2 - .05), sy * (w / 2 - .05), (h - .04) / 2, .05, .05, h - .04, finish, .004)
    for sign in (-1, 1):
        box(0, sign * (w / 2 - .04), h - .1, w - .1, .022, .08, finish, .003)
        box(sign * (w / 2 - .04), 0, h - .1, .022, w - .1, .08, finish, .003)


def round_table(r=.38, h=.74, top=("#e8e2d8", "cover"), leg="ink"):
    lathe([(0, h - .03), (r, h - .03), (r + .005, h - .015), (r, h), (0, h)], top, name="Table top")
    sweep([(0, 0, .02), (0, 0, h - .03)], .05, .05, leg, square=2, sides=16, name="Pedestal", up=(1, 0, 0))
    lathe([(0, 0), (.24, 0), (.25, .012), (.2, .025), (0, .03)], leg, name="Foot")


def pendant(at, drop=.9, shade=("#d9c9a8", "cover"), radius=.16, energy=18, colour=(1, .72, .45), lit=True):
    x, y, z = at
    sweep([(x, y, z), (x, y, z - drop)], .006, .006, "ink", square=2, sides=6, name="Cord", up=(1, 0, 0))
    lathe([(0, 0), (radius, -radius * .9), (radius * 1.02, -radius * .95), (.02, -.01)], shade,
          at=(x, y, z - drop), name="Pendant")
    if lit:
        lamp = light.lamp("POINT", (x, y, z - drop - radius * .5), energy, colour)
        lamp.data.shadow_soft_size = .05


def jar(h=.22, r=.08, finish="celadon"):
    outline = curve([(r * .6, 0), (r, h * .3), (r * .95, h * .75), (r * .55, h * .92), (r * .45, h)], 30)
    lathe([(0, .003), *((p.x, p.y) for p in outline), (0, h)], finish, name="Jar", wobble=.004)


def willow(height=5.5, seed=0):
    """Weeping willow: a leaning trunk, a few limbs and long hanging strands of narrow leaves."""
    r = rng("willow", seed)
    trunk = curve([(0, 0, 0), (.15, 0, height * .3), (.1, .1, height * .55), (.35, 0, height * .75)], 30)
    sweep(trunk, [.26, .2, .16, .1], [.26, .2, .16, .1], ("#5d5146", "cover"), square=2, sides=16, name="Trunk")
    leaves = Builder()
    for k in range(9):
        a = k * 2.4
        tip = Vector((math.cos(a) * r.uniform(1.4, 2.4), math.sin(a) * r.uniform(1.2, 2.0), height * r.uniform(.8, 1.0)))
        limb = curve([trunk[-8], (trunk[-8] + tip) / 2 + Vector((0, 0, .5)), tip], 12)
        sweep(limb, [.07, .02], [.07, .02], ("#5d5146", "cover"), square=2, sides=8, name="Limb")
        for p in limb[2:]:
            for _ in range(14):
                start = Vector(p) + Vector([r.gauss(0, .3) for _ in range(3)])
                fall = r.uniform(1.0, height * .6)
                drift = Vector((r.gauss(0, .08), r.gauss(0, .08), 0))
                for i in range(int(fall / .07)):  # small narrow leaves down a fine hanging stem
                    at = start + drift * (i * .07 / fall) ** 2 - Vector((0, 0, i * .07))
                    side = Vector((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized() * .009
                    tip = at + Vector((r.gauss(0, .015), r.gauss(0, .015), -.06))
                    leaves.patch([at - side, at + side, tip], [(0, 1, 2)], [(0, 0), (1, 0), (.5, 1)],
                                 r.choice(("leaf_light", "leaf_light", "leaf", ("#a3b56c", "cover"))))
    leaves.build("Willow leaves", smooth=180)


def water(x0, x1, y0, y1, colour="3f5a5a"):
    g = Graph("Lake")
    at = g.vector("MULTIPLY", g.world(), (1, 3.5, 1))
    ripple = g.node("TexNoise", {"Vector": at, "Scale": 1.4, "Detail": 6.}).outputs[0]
    bump = g.node("Bump", {"Height": ripple, "Strength": .12}).outputs[0]
    g.surface(Base_Color=linear(colour), Roughness=.08, Normal=bump, Specular_IOR_Level=.6)
    panel([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], g.material, "Water")


def hills(y, colour, haze, peaks, base=0., scale=1.):
    """A ridge line as one flat silhouette in the haze."""
    g = Graph(f"Hills {colour}")
    g.set(g.output, "Surface", g.node("Emission", {"Color": g.mix(haze, linear(colour), linear("c9d3d6")),
                                                  "Strength": 1.}).outputs[0])
    pts = [(x * scale, y, base + h * scale) for x, h in peaks]
    b = Builder()
    b.grid([[(x, yy, base - 2) for x, yy, _ in pts], pts], g.material)
    b.build("Hills", smooth=180)


def tiled_roof(x, y, z, w, d, rise, finish=("#4a5058", "cover"), eave=.4, hip=False):
    """A pitched roof of grey tile over a box from x-w/2..x+w/2, y-d/2..y+d/2, wall top at z."""
    b = Builder()
    for sign in (-1, 1):
        line = [(sign * t * (d / 2 + eave), z + rise * (1 - t) ** 1.3) for t in (k / 10 for k in range(11))]
        b.grid([[(xx, y + yy, zz) for yy, zz in line] for xx in (x - w / 2 - eave, x + w / 2 + eave)], finish)
    b.build("Roof", smooth=50)
    sweep([(x - w / 2 - eave - .1, y, z + rise + .08), (x + w / 2 + eave + .1, y, z + rise + .08)], .16, .16,
          ("#3a3f45", "cover"), square=3, sides=8, name="Ridge")
    for sign in (-1, 1):  # upturned corner ridges
        sweep([(x + sign * (w / 2 + eave), y - d / 2 - eave, z + .05), (x + sign * (w / 2 + eave + .25), y - d / 2 - eave - .25, z + .4)],
              .1, .1, ("#3a3f45", "cover"), square=3, sides=8, name="Corner")
