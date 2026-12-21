"""a01 · The campus gate on an early-autumn morning. --set shot=wide|close|photo with view V or P.

Street along x, campus behind the gate at +y. The volunteer stands on the clear paving left of the
gate opening. The main route runs left past the bakery, a side lane opens to the right. Signs stay
blank for app text.
"""
from outdoors import paint, plane_tree

SHOTS = {  # view: (eye, lens, shift_x, shift_y, yaw)
    "wide": {"V": ((-2.6, -15.5, 1.62), 24., 0., .08, 0.), "P": ((-1.6, -13.0, 1.6), 36., 0., .1, 0.)},
    "close": {"V": ((-2.6, -9.5, 1.6), 30., 0., .07, 0.), "P": ((-2.4, -9.5, 1.6), 40., 0., .2, 0.)},
    "photo": {"P": ((-3.4, -5.6, 1.5), 26., 0., .14, -.32), "V": ((-3.4, -5.6, 1.5), 26., 0., .1, -.32)},
}


def flat(name, a, b=None, kind="wash"):
    return paint(None, a, b, 0., kind)


def bicycle(colour):
    """City bike along x, standing on its wheels. Origin under the bottom bracket."""
    for x in (-.52, .52):
        ring = [(x + .33 * math.cos(a), 0, .34 + .33 * math.sin(a)) for a in (i * math.tau / 40 for i in range(41))]
        sweep(ring, .035, .035, ("#2b2b2b", "cover"), up=(0, 1, 0), square=2, sides=8, caps=False, name="Tyre")
        sweep([(x, 0, .34), (x * .2, 0, .3)], .008, .008, "steel", square=2, sides=6, name="Hub")
    frame = ("#" + colour, "cover")
    for path in ([(-.52, 0, .34), (0, 0, .3), (-.12, 0, .78)], [(0, 0, .3), (.4, 0, .72)], [(-.12, 0, .74), (.38, 0, .74)],
                 [(.52, 0, .34), (.4, 0, .74), (.36, 0, .92)]):
        sweep(path, .028, .028, frame, up=(0, 1, 0), square=2, sides=8, name="Frame")
    sweep([(.36, -.24, .94), (.36, .24, .94)], .02, .02, "steel", square=2, sides=8, name="Bars")
    cushion(.22, .1, .05, ("#3a3330", "cover"), (-.14, 0, .82), seed=colour, plump=.5)
    box(-.6, 0, .66, .34, .14, .012, "steel", .002)  # rear rack
    box(.64, 0, .8, .24, .3, .2, ("#5d5f5a", "cover"), .01)  # basket


def tiled_cap(x0, x1, y, z, depth, name="Cap"):
    """Grey tile coping with a little overhang, the way campus walls are finished."""
    box((x0 + x1) / 2, y, z + .03, x1 - x0 + .1, depth + .16, .06, ("#59616a", "cover"), .01)
    box((x0 + x1) / 2, y, z + .09, x1 - x0 + .04, .1, .07, ("#444b53", "cover"), .01)


def gate():
    shot = choices.get("shot", "wide")
    for view, eye in SHOTS[shot].items():
        look_from(view, *eye)
    section("street")
    stone, plaster = "stone", ("#d8d4cc", "cover")
    box(0, -7.5, -.05, 80, 7, .1, ("#5d5f63", "cover"), 0)  # road
    box(0, -25, -.06, 80, 29, .1, ("#a9a49a", "cover"), 0)  # far pavement, behind the camera
    for x in range(-40, 41, 3):
        box(x, -5.6, .002, 1.6, .14, .004, ("#cfcac0", "cover"), 0)  # centre line, dashed
    box(0, -4.0, .075, 80, .16, .15, stone, .02)  # kerb
    r = rng("paving")
    for i in range(-48, 49):
        for j in range(8):
            x, y = i * .6 + (j % 2) * .3, -3.75 + j * .5
            box(x, y, .075, .59, .49, .15 + r.uniform(-.006, .006), ("#b8b2a8" if (i + j) % 5 else "#aea79c", "cover"), .01)
    box(0, 20, -.01, 80, 40, .02, ("#a8a294", "cover"), 0)  # campus forecourt
    for x in range(-24, 25, 6):
        if abs(x) < 4:
            continue
        box(x, -.2, .2, .32, .32, .4, stone, .02)  # bollard plinth along the wall line

    section("gate", (0, 0, 0), "inspect")
    for sign in (-1, 1):
        box(sign * 3.2, 0, 1.75, .9, .9, 3.5, stone, .02)
        box(sign * 3.2, 0, 3.55, 1.06, 1.06, .1, stone, .02)
        box(sign * 4.75, 0, 1.25, .5, .5, 2.5, stone, .02)
    box(0, 0, 3.95, 7.6, .8, .7, ("#cdc8be", "cover"), .02)  # lintel
    box(0, -.41, 3.95, 3.4, .02, .46, ("#2f3437", "cover"), .004)  # blank sign board for UI text
    tiled_cap(-3.9, 3.9, 0, 4.3, .8)
    for sign in (-1, 1):
        box(sign * 3.97, 0, 2.5, .03, .03, .1, "steel", 0)
    for k in range(9):  # the sliding gate, pushed back behind the right pier
        box(4.0 + k * .32, .7, 1.0, .03, .03, 1.7, ("#2b2e30", "cover"), .002)
    box(5.3, .7, .2, 2.8, .05, .05, ("#2b2e30", "cover"), .002)
    box(5.3, .7, 1.82, 2.8, .05, .05, ("#2b2e30", "cover"), .002)

    section("wall", (0, 0, 0))
    for sign in (1,):  # on the left the bakery meets the gate directly
        x0, x1 = 5.0, 13.5
        box((x0 + x1) / 2, 0, .45, x1 - x0, .5, .9, plaster, .02)
        tiled_cap(x0, x1, 0, .9, .5)
        for k in range(int((x1 - x0) / .16)):
            box(x0 + .08 + k * .16, 0, 1.55, .025, .025, 1.2, ("#2b2e30", "cover"), .002)
        box((x0 + x1) / 2, 0, 2.17, x1 - x0, .04, .04, ("#2b2e30", "cover"), .002)
        for k in range(int((x1 - x0) / 2.4) + 1):
            box(x0 + k * 2.4, 0, 1.15, .42, .55, 2.3, plaster, .02)
            box(x0 + k * 2.4, 0, 2.33, .5, .62, .06, ("#59616a", "cover"), .01)
    # Guard booth just inside, to the right.
    box(6.2, 3.2, 1.4, 2.4, 2.0, 2.8, plaster, .03)
    box(6.2, 2.19, 1.55, 1.4, .02, .9, ("#4d5257", "cover"), .004)
    tiled_cap(4.9, 7.5, 3.2, 2.8, 2.0)
    # The side lane on the right turns off between the wall and the next building.
    box(19.5, 3.0, 4.5, 8.0, 7.0, 9.0, ("#e2ddd2", "cover"), .03)
    for fx in (16.5, 18.5, 20.5, 22.5):
        for fz in (2.0, 5.0, 8.0):
            box(fx, -.52, fz, 1.0, .04, 1.3, ("#4d5257", "cover"), .004)

    section("bakery", (-8.7, -.5, 0), "inspect")
    bakery(-8.7)
    box(-2.62, -.452, 2.25, .34, .02, 1.5, ("#2f3437", "cover"), .004)  # vertical name plaque, blank

    section("bicycles", (6.2, -1.1, 0))
    for k, colour in enumerate(("3f4a5d", "6f4a4c", "56695d", "2b2e30", "8a7a68")):
        with place(5.0 + k * .62, -1.3, .15, turn=math.pi / 2 + .12 * (k % 2) - .06):
            bicycle(colour)
    box(6.2, -1.3, .3, 3.4, .05, .05, "steel", .005)

    section("trees")
    for x, scale, turn in ((-13.6, 4.4, .3), (9.6, 4.8, 2.2), (-22.5, 4.2, 1.1), (19.5, 4.6, 4.0)):
        with place(x, -3.2, .15, turn=turn, scale=scale):
            plane_tree(None)
    for x in (-4.5, 4.5):
        for y in (6, 12, 18, 24):
            with place(x + (y % 5) * .1, y, 0, turn=y, scale=3.6 + (y % 7) * .1):
                plane_tree(None)
    box(0, 30, 5, 22, 8, 10, ("#e6e3dc", "cover"), .05)  # teaching building beyond
    for fx in range(-9, 10, 2):
        for fz in (2.5, 5.5, 8.5):
            box(fx, 25.95, fz, 1.1, .05, 1.4, ("#5b6166", "cover"), .004)
    box(0, 30, 10.3, 23, 9, .6, ("#59616a", "cover"), .02)
    box(-16.0, 3, 4.5, 4, 6, 9, ("#dcd6cc", "cover"), .03)  # next building along the left route
    g = Graph("Gate sky")
    rise = g.node("SeparateXYZ", {0: g.world()}).outputs[2]  # metres up the backdrop, so any frame sees one sky
    sky = g.node("Emission", {"Color": g.mix(g.remap(rise, 0, 70), linear("eef0ef"), linear("9fb6c9")), "Strength": 1.25})
    g.set(g.output, "Surface", sky.outputs[0])
    panel([(-200, 120, -5), (200, 120, -5), (200, 120, 400), (-200, 120, 400)], g.material, "Sky")

    light.world(.85, (.86, .9, .96))
    sun = light.lamp("SUN", (0, 0, 20), 3.4, (1, .95, .86), (14, 22, 0))
    sun.data.angle = math.radians(2.5)
    scene.render.film_transparent = False
    scene.view_settings.look = "AgX - Base Contrast"


def bakery(cx, w=6.8):
    """Two-storey corner bakery: timber shopfront, lit window with loaves, canvas awning, blank sign."""
    x0 = cx - w / 2
    box(cx, 3.0, 3.6, w, 6.0, 7.2, ("#d9d0c2", "cover"), .03)
    box(cx, -.05, 1.5, w - 1.0, .08, 2.6, ("#6b5a4a", "cover"), .01)  # timber shopfront
    glass = mat("glass")
    for x in (cx - 1.75, cx, cx + 1.75):
        panel([(x - .75, -.12, .5), (x + .75, -.12, .5), (x + .75, -.12, 2.55), (x - .75, -.12, 2.55)], glass, "Glass")
        box(x, .2, 1.5, 1.5, .02, 2.05, ("#f0c98e", "cover"), 0)  # warm interior
        for k in range(5):
            lathe([(0, 0), (.09, .01), (.1, .05), (.06, .09), (0, .1)], ("#b9814a", "cover"), (x - .5 + k * .25, -.02, .9),
                  segments=16, name="Loaf")
        box(x, -.02, .86, 1.4, .3, .04, ("#6b5a4a", "cover"), .005)
    box(cx, -.06, 3.25, w - 1.6, .05, .55, ("#2f3437", "cover"), .004)  # blank sign
    for fx in (cx - 2, cx, cx + 2):
        box(fx, -.02, 5.2, 1.2, .04, 1.4, ("#4d5257", "cover"), .004)  # upper windows
    a, b = x0 + .4, x0 + w - .4
    span = [a + (b - a) * k / 80 for k in range(81)]
    rows = []
    for i in range(14):  # canvas awning on a frame
        t = i / 13
        rows.append([(x, -.1 - 1.35 * t, 2.95 - .55 * t - .02 * math.sin(t * math.pi)) for x in span])
    hem = [(x, -1.45, 2.4 - .2 * abs(math.sin((x - a) * math.pi / .56)) ** .6) for x in span]
    awning = Builder()
    awning.grid(rows, ("#9c6851", "fabric"))
    awning.grid([rows[-1], hem], ("#9c6851", "fabric"))
    awning.build("Awning", smooth=60)


builders["gate"] = gate
