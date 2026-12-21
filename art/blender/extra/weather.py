"""Times of day, weather and seasons for a room's window view and light.

`prepare(name)` runs before the shell is built and changes what outdoors.build makes: the sky,
the haze and the colour of every tree. `finish(name, opening)` runs after light.room and
changes the light itself, then adds raindrops on the glass. Geometry is otherwise unchanged,
so every atmosphere shares the furniture layers and differs only in its window and its light.
"""
import math

import bpy
from mathutils import Vector

from geo import Builder, rng
import outdoors
from stage import backstage, opts

ATMOSPHERES = {
    "overcast_morning": dict(sky=("9aa4ac", "d3d7d9"), cloud="e2e4e4", veil=1.0, haze="b3babd", air=1.45,
                             sun=0., panel=(68, (.86, .9, .96)), world=(.6, (.86, .89, .93))),
    "sunset": dict(sky=("6f7aa6", "f2b27a"), cloud="f6c49c", veil=.7, haze="d9a98a", air=1.6,
                   sun=7., sun_colour=(1, .55, .28), sun_drop=.22, panel=(45, (1, .72, .5)),
                   world=(.45, (1, .8, .66))),
    "rain_afternoon": dict(sky=("6b757e", "959ea6"), cloud="a3aab0", veil=1.0, haze="8c959c", air=1.05,
                           sun=0., panel=(38, (.78, .84, .92)), world=(.4, (.8, .84, .9)), rain=True,
                           leaves=(.8, .92)),
    "rain_night": dict(night=True, sky=("0a111d", "1d2838"), cloud="2a3546", veil=.5, haze="1a2433", air=.8,
                       rain=True),
    "autumn": dict(leaves="autumn"),
    "winter": dict(sky=("a9b4bd", "dfe3e5"), cloud="eef0f0", veil=.9, haze="c3cbcf", air=1.6, sun=.7,
                   panel=(110, (.9, .93, .98)), leaves="winter", snow=True),
    "spring": dict(leaves="spring"),
}
AUTUMN = ["b8792f", "d9a441", "a35a2e", "c98f3d", "8f6a35", "d1b155"]
SPRING = ["7fa35a", "a9c47a", "e3b3c0", "f0d3da", "8fb36a", "c9dc9a"]
WINTER = ["6f6a63", "8b857c", "7a756e", "958f86", "6a665f", "8a8680"]


def hexmix(a, b, t):
    pa, pb = (tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in (a, b))
    return "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def prepare(name):
    """Before the shell: point outdoors at this atmosphere's sky and foliage."""
    spec = ATMOSPHERES.get(name)
    if not spec:
        return
    outdoors.MOOD.update({k: spec[k] for k in ("sky", "cloud", "veil", "haze", "air") if k in spec})
    leaves = spec.get("leaves")
    original = outdoors.paint
    palette = {"autumn": AUTUMN, "spring": SPRING, "winter": WINTER}.get(leaves)
    counter = iter(range(10 ** 6))

    def paint(window, a, b=None, haze=0., kind="plain"):
        if kind == "leaf" and palette:
            k = next(counter)
            a, b = palette[k % len(palette)], palette[(k + 2) % len(palette)]
        elif kind == "leaf" and isinstance(leaves, tuple):  # rain: the same greens, darker and greyer
            a, b = hexmix(a, "55606a", 1 - leaves[0]), hexmix(b or a, "55606a", 1 - leaves[1])
        elif spec.get("snow") and a in ("59616a", "444b53"):  # snow lies on the roofs
            a, b = "e9ecee", "dde2e6"
        elif spec.get("snow") and kind == "wash" and a in ("74876f",):
            a, b = "c9cfcf", "dfe3e3"
        return original(window, a, b, haze, kind)

    outdoors.paint = paint
    outdoors._cache.clear()


def finish(name, opening):
    """After light.room: relight the window, the room and the world for this atmosphere."""
    spec = ATMOSPHERES.get(name)
    if not spec:
        return
    scene = bpy.context.scene
    lights = [o for o in scene.objects if o.type == "LIGHT"]
    panel = next((o for o in lights if "daylight" in o), None)
    sun = next((o for o in lights if o.data.type == "SUN"), None)
    if not opts.night:
        if "panel" in spec and panel:
            panel.data.energy, panel.data.color = spec["panel"][0], spec["panel"][1]
        if sun:
            sun.data.energy = spec.get("sun", sun.data.energy)
            if "sun_colour" in spec:
                sun.data.color = spec["sun_colour"]
            if "sun_drop" in spec:  # low evening sun reaches further across the floor
                aim = sun.matrix_world.to_quaternion() @ Vector((0, 0, -1))
                aim.z *= spec["sun_drop"] / .62
                sun.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
        if "world" in spec:
            node = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
            node.inputs["Strength"].default_value = spec["world"][0]
            node.inputs["Color"].default_value = (*spec["world"][1], 1)
    if spec.get("rain"):
        raindrops(opening)
    if spec.get("leaves") == "winter":
        for ob in scene.objects:
            if ob.name.startswith("Plane tree leaves"):
                ob.hide_render = True
                ob["bare"] = True


def raindrops(opening, count=420):
    """Beads of water on the outside of the glass: small flattened domes, a few running."""
    r = rng("rain")
    b = Builder()
    c, along, out = opening.centre, opening.along, -opening.inward
    up = Vector((0, 0, 1))
    panes = [o for o in bpy.context.scene.objects if o.name.startswith("Glass")]
    face = max((o.matrix_world @ Vector(k)).dot(out) for o in panes for k in o.bound_box)
    glass = c + out * (face - c.dot(out) + .0015)  # on the outermost pane
    for _ in range(count):
        s, v = r.uniform(-.5, .5) * opening.width, r.uniform(-.5, .5) * opening.height
        size = r.choice((.0025, .003, .004, .0055))
        centre = glass + along * s + up * v
        ring = [centre + (along * math.cos(a) + up * math.sin(a) * 1.25) * size for a in
                (k * math.tau / 10 for k in range(10))]
        b.fan(ring + [], "glass")
        dome = centre + out * size * .5
        n = len(ring)
        for k in range(n):
            b.patch([ring[k], ring[(k + 1) % n], dome], [(0, 1, 2)], [(0, 0)] * 3, "glass")
        if r.random() < .12:  # a trail where a drop has run down
            tail = [centre - up * t for t in (.0, .03, .06)]
            for a, z in zip(tail, tail[1:]):
                b.patch([a - along * .0012, a + along * .0012, z + along * .0008, z - along * .0008],
                        [(0, 1, 2, 3)], [(0, 0)] * 4, "glass")
    drops = b.build("Raindrops", smooth=180)
    drops["outside"] = True
    return backstage(drops)
