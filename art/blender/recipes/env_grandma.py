"""Future story environment: Grandma's courtyard home in Hangzhou, a clear autumn afternoon.

Whitewashed walls under grey tile, stepped horse-head gables, dark timber lattice doors, a
flagstone court with her potted plants, the stone table where she keeps score at cards, an
osmanthus, a moon gate to the lane and the front gate behind the camera.
--set shot=wide|table|moon_gate with view V or P. Reference renders for painted backgrounds.
"""
from extra import catalog, env, refs
from outdoors import plane_tree

SHOTS = {  # shot: view: (eye, lens, shift_x, shift_y, yaw). Yaw turns left from looking along +y.
    "wide": {"V": ((0, -5.1, 1.55), 22., 0., .1, 0.), "P": ((.4, -5.0, 1.5), 24., 0., .14, 0.)},
    "table": {"V": ((-.9, -3.4, 1.25), 30., 0., .02, -.55), "P": ((-.6, -3.2, 1.25), 30., 0., .05, -.55)},
    "moon_gate": {"V": ((2.6, -2.7, 1.5), 26., 0., .04, 1.44), "P": ((2.2, -2.5, 1.45), 26., 0., .08, 1.44)},
}
WHITE, TILE, TIMBER = ("#ece8df", "cover"), ("#3a3f45", "cover"), ("#3d2f27", "cover")


def courtyard():
    refs.install()
    for view, eye in SHOTS[choices.get("shot", "wide")].items():
        look_from(view, *eye)
    section("court")
    r = rng("flags")
    for i in range(-10, 11):
        for j in range(-10, 6):
            box(i * .62 + (j % 2) * .2, j * .55, .03, .6, .53, .06 + r.uniform(-.008, .008),
                ("#a9a396" if (i * 7 + j) % 4 else "#9d978a", "cover"), .015)
    for k in range(40):  # moss in the joints near the walls
        box(r.uniform(-5.8, 5.8), r.uniform(-5, 3), .062, r.uniform(.1, .3), .02, .004, ("#6e7a52", "cover"), 0)

    section("house", (0, 3.5, 0), "inspect")
    box(0, 4.2, 2.1, 10, 1.4, 4.2, WHITE, .02)
    box(0, 3.49, .25, 10, .02, .5, ("#c9c3b6", "cover"), 0)  # rain-stained plinth
    for x in (-3.2, -1.1, 1.1, 3.2):
        box(x, 3.45, 1.4, .18, .18, 2.8, TIMBER, .01)
        lathe([(0, 0), (.16, 0), (.15, .12), (0, .14)], "stone", at=(x, 3.45, 0), segments=16, name="Post base")
    for x0, x1 in ((-3.1, -1.2), (-1.0, 1.0), (1.2, 3.1)):
        env.lattice(x0, x1, .3, 2.6, 3.5, cell=.16, finish=("#4a3a30", "cover"), paper="f3e2c2")
    box(0, 3.4, .15, 7, .6, .3, "stone", .02)
    box(0, 3.45, 2.85, 7, .2, .1, TIMBER, .01)
    env.tiled_roof(0, 3.6, 2.9, 7.4, 1.6, 1.1)
    for sign in (-1, 1):  # stepped horse-head gables
        for k, h in enumerate((4.6, 5.2, 5.8)):
            x = sign * (5.0 - k * 1.1)
            box(x, 4.2, h / 2, 1.1, 1.5, h, WHITE, .02)
            box(x, 4.2, h + .08, 1.25, 1.7, .16, TILE, .02)
    for x in (-2.5, 2.4):  # red lanterns either side of the main door
        sweep([(x, 3.3, 2.85), (x, 3.3, 2.55)], .01, .01, "ink", square=2, sides=6, name="Cord", up=(1, 0, 0))
        lathe([(0, 0), (.14, .05), (.17, .18), (.14, .31), (0, .36)], ("#a8382c", "cover"), at=(x, 3.3, 2.18),
              segments=24, name="Lantern")
    for k in range(9):  # drying persimmons on a string by the door
        lathe([(0, 0), (.035, .01), (.04, .04), (.02, .065), (0, .07)], ("#d9782f", "cover"), at=(3.7, 3.35, 2.4 - k * .1),
              segments=12, name="Persimmon")
    sweep([(3.7, 3.35, 2.75), (3.7, 3.35, 1.45)], .006, .006, ("#8a6a4a", "cover"), square=2, sides=5, name="String", up=(1, 0, 0))
    with place(-3.9, 3.1, 0, turn=math.pi / 2):  # a bicycle leaning on the wall
        catalog_bike()
    lathe([(0, 0), (.3, 0), (.36, .25), (.36, .55), (.32, .62), (0, .6)], ("#5a4a3c", "cover"), at=(4.3, 2.9, 0),
          name="Water urn")
    lathe([(0, .55), (.33, .58), (.34, .6), (0, .6)], ("#2f3a3a", "liquid"), at=(4.3, 2.9, 0), name="Water")

    section("garden_wall", (-5.5, 0, 0))
    for sign in (-1, 1):
        box(sign * 6.2, -1, 1.4, .3, 9, 2.8, WHITE, .02)
        box(sign * 6.2, -1, 2.9, .5, 9.2, .18, TILE, .02)
    for x0, x1 in ((-6.2, -1.0), (1.0, 6.2)):  # the front wall with its gate, seen in the reverse shot
        box((x0 + x1) / 2, -5.5, 1.4, x1 - x0, .3, 2.8, WHITE, .02)
        box((x0 + x1) / 2, -5.5, 2.9, x1 - x0, .5, .18, TILE, .02)
    for sign in (-1, 1):  # double gate, swung open into the court
        box(sign * .97, -5.05, 1.1, .06, .9, 2.2, ("#5a3e30", "cover"), .01)
    ring = [(-6.05, -1.5 + math.cos(a) * 1.0, 1.15 + math.sin(a) * 1.0) for a in (i * math.tau / 48 for i in range(49))]
    sweep(ring, .12, .2, ("#d9d3c6", "cover"), up=(1, 0, 0), square=3, sides=12, caps=False, name="Moon gate")
    for z in (.6, 1.2, 1.8):  # leak windows in the wall, tiled in a lattice
        box(6.05, -3.2, z + .2, .04, .5, .5, ("#8f8a80", "cover"), .01)
        box(6.05, -3.2, z + .2, .05, .06, .5, ("#d9d3c6", "cover"), .005)

    section("plants", (2.6, 1.6, 0), "water")
    for k, (x, y, s) in enumerate(((2.4, 2.4, .9), (3.0, 2.2, .7), (-3.4, 2.5, .8), (-2.8, 2.3, .6), (4.6, 1.5, 1),
                                   (-5.3, -3.6, .9), (5.4, -4.4, .8))):
        with place(x, y, 0, turn=k, scale=s):
            potted_plant(stage="mature")
    with place(-4.9, 2.6, 0, scale=1.2):
        catalog.bamboo()
    with place(5.0, -.5, 0):
        catalog.bonsai()
    with place(2.6, .8, 0, turn=1.2, scale=1.6):
        plane_tree(None)  # stands in for the osmanthus

    section("table", (1.4, -.6, 0), "meal")
    lathe([(0, .7), (.52, .7), (.55, .74), (.52, .78), (0, .78)], "stone", at=(1.4, -.6, 0), name="Stone table")
    lathe([(.18, 0), (.22, .1), (.14, .4), (.18, .7), (0, .7)], "stone", at=(1.4, -.6, 0), name="Pedestal")
    for k in range(4):
        a = k * math.pi / 2 + .4
        lathe([(0, 0), (.17, 0), (.15, .2), (.19, .42), (0, .44)], "stone",
              at=(1.4 + .85 * math.cos(a), -.6 + .85 * math.sin(a), 0), name="Drum stool")
    with place(1.25, -.45, .78, turn=.3):
        tea_set()
    for k in range(14):  # a game of cards left mid-hand, and her score pad
        box(1.55 + r.uniform(-.2, .2), -.85 + r.uniform(-.12, .12), .782 + k * .0004, .056, .088, .0008,
            ("#f2efe6", "cover"), 0, rot=(0, 0, r.uniform(0, 3)))
    box(1.75, -.4, .783, .1, .14, .004, ("#efe6cf", "cover"), .001)
    with place(1.8, -.42, .786, turn=.6):
        pencil()

    section("backdrop")
    env.sky("8fa9c2", "e3e7e6", 1.3)
    env.sky("8fa9c2", "e3e7e6", 1.3, y=-110)
    env.sky("8fa9c2", "e3e7e6", 1.3, y=-110, side=True)
    env.sky("8fa9c2", "e3e7e6", 1.3, y=110, side=True)
    for x, h in ((-9, 7), (9, 6.5), (0, 8)):  # neighbouring roofs over the walls
        box(x, 9, h / 2, 6, 4, h, WHITE, .03)
        env.tiled_roof(x, 9, h, 6, 4, 1.2)
    env.hills(60, "8c9c94", .55, [(-80, 6), (-40, 14), (-10, 9), (20, 16), (60, 8), (90, 5)])
    env.outdoors(3.4, (1, .94, .84), (50, 0, -38))


def catalog_bike():
    """Grandma's old black bicycle with a basket."""
    for x in (-.52, .52):
        ring = [(x + .33 * math.cos(a), 0, .34 + .33 * math.sin(a)) for a in (i * math.tau / 40 for i in range(41))]
        sweep(ring, .035, .035, ("#2b2b2b", "cover"), up=(0, 1, 0), square=2, sides=8, caps=False, name="Tyre")
    for path in ([(-.52, 0, .34), (0, 0, .3), (-.12, 0, .78)], [(0, 0, .3), (.4, 0, .72)], [(-.12, 0, .74), (.38, 0, .74)],
                 [(.52, 0, .34), (.4, 0, .74), (.36, 0, .92)]):
        sweep(path, .028, .028, ("#1f2224", "cover"), up=(0, 1, 0), square=2, sides=8, name="Frame")
    sweep([(.36, -.24, .94), (.36, .24, .94)], .02, .02, "steel", square=2, sides=8, name="Bars")
    box(.64, 0, .8, .26, .32, .2, ("#8a6a4a", "fabric"), .01)


builders["env_grandma"] = courtyard
