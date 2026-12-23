"""Future story environment: a small neighbourhood teahouse, afternoon. Grandma's stall is its counter.

Timber posts on plaster, paper lattice windows glowing with daylight, four square tables with
tea sets, a counter with a copper kettle and shelves of tea jars, lanterns overhead.
"""
from extra import catalog, env, refs

SHOTS = {  # --set shot=wide|counter|table
    "wide": {"V": ((-.3, -3.4, 1.45), 24., 0., .05, 0.), "P": ((0, -3.3, 1.4), 28., 0., .08, 0.)},
    "counter": {"V": ((-.5, -.5, 1.4), 28., 0., .03, -.76), "P": ((-.3, -.3, 1.4), 30., 0., .06, -.76)},
    "table": {"V": ((.6, -2.3, 1.15), 26., 0., .04, .42), "P": ((.4, -2.2, 1.15), 28., 0., .06, .42)},
}


def teahouse():
    refs.install()
    for view, eye in SHOTS[choices.get("shot", "wide")].items():
        look_from(view, *eye)
    section("room")
    env.room_box(-3.4, 3.4, -4.0, 3.0, 3.1, wall=("#e3dccf", "cover"), openings=((-2.8, -.6, .9, 2.4),))
    for x in (-3.3, -.5, 3.3):
        box(x, 2.95, 1.55, .16, .16, 3.1, ("#4a372b", "cover"), .01)
    box(0, 2.95, 2.95, 6.8, .16, .14, ("#4a372b", "cover"), .01)
    env.lattice(-2.8, -.6, .9, 2.4, 3.02, cell=.14, finish=("#4a372b", "cover"), paper="f6e7c8")
    section("counter", (1.9, 2.2, 0), "talk")
    box(1.9, 2.1, .5, 2.6, .6, 1.0, ("#5a4334", "cover"), .01)
    box(1.9, 2.1, 1.02, 2.7, .7, .05, "walnut", .004)
    with place(1.2, 2.1, 1.045):
        lathe([(0, 0), (.12, 0), (.15, .08), (.13, .18), (.06, .22), (.05, .25), (0, .26)], ("#a8663f", "cover"),
              name="Kettle")
    for k in range(3):
        box(1.9, 2.82, 1.4 + k * .45, 2.6, .3, .03, "walnut", .003)
        for j in range(7):
            with place(.8 + j * .36, 2.82, 1.415 + k * .45):
                env.jar(.2 + (j % 3) * .03, .07, ("celadon", "porcelain", ("#6f4a4c", "cover"))[(j + k) % 3])
    section("tables", (-1.2, -.2, 0), "sit")
    seats = ((1, 2), (1, 3), (), (), (1, 3))  # only chairs that stand clear of each other in the wide shot
    for k, (x, y) in enumerate(((-2.1, .9), (-.3, .9), (-2.1, -1.1), (-.2, -1.2), (1.75, .1))):
        with place(x, y, 0, turn=.05 * k):
            env.square_table(.82, .76)
            with place(0, 0, .76, turn=k):
                if k % 2 == 0:
                    tea_set()
                else:
                    teacup()
        for side, (dx, dy, turn) in enumerate(((0, -.62, 0), (0, .62, math.pi), (-.62, 0, -math.pi / 2), (.62, 0, math.pi / 2))):
            if side not in seats[k]:
                continue
            with place(x + dx, y + dy, 0, turn=turn):
                catalog.chair_wooden()
    with place(-.95, .55, 0, turn=.25):  # the musician's guitar case, leaning on a chair
        b = Builder()
        outline = [(-.18, 0), (.18, 0), (.2, .25), (.15, .45), (.17, .62), (.12, .75), (.06, 1.05), (-.06, 1.05),
                   (-.12, .75), (-.17, .62), (-.15, .45), (-.2, .25)]
        b.prism([(x, z) for x, z in outline], -.06, .06, ("#2b2b2b", "cover"))
        b.build("Guitar case", bevel=.02, matrix=Matrix.Rotation(-1.35, 4, "X") @ Matrix.Rotation(0, 4, "Z"))
    box(-1.2, -.2, .004, 3.2, 2.2, .008, ("#8c5e4d", "fabric"), .002)  # worn runner under the tables
    for x in (-2.6, -1.0, .6, 2.2):  # ceiling beams
        box(x, -.5, 3.0, .16, 7, .18, ("#4a372b", "cover"), .01)
    with place(2.5, 1.95, 1.045):  # her scale, a thermos and an abacus for the till
        box(0, 0, .03, .2, .16, .06, "steel", .006)
        lathe([(0, .06), (.09, .07), (.1, .08), (0, .08)], "steel", name="Scale pan")
        lathe([(0, 0), (.055, 0), (.06, .3), (.03, .34), (0, .35)], ("#b8473a", "cover"), at=(.35, .05, 0), name="Thermos")
        box(-.4, -.05, .012, .32, .14, .024, "walnut", .003)
        for row in range(7):
            for bead in range(5):
                lathe([(0, 0), (.01, .006), (0, .012)], ("#3a2a22", "cover"), at=(-.54 + row * .045, -.1 + bead * .022, .024),
                      segments=8, name="Bead")
    for x, y in ((-3.0, 2.5), (3.0, -3.4)):
        with place(x, y, 0):
            potted_plant()
    box(-.5, -3.95, 2.2, 1.2, .04, .5, ("#3a2a22", "cover"), .005)  # blank name board over the door

    section("lanterns")
    for x, y in ((-2.1, .9), (-.3, .9), (-2.1, -1.1), (-.2, -1.2)):
        sweep([(x, y, 3.1), (x, y, 2.4)], .006, .006, "ink", square=2, sides=6, name="Cord", up=(1, 0, 0))
        with place(x, y, 2.05):
            catalog.lantern(0)
        lamp = light.lamp("POINT", (x, y, 2.25), 25, (1, .7, .42))
        lamp.data.shadow_soft_size = .1
    light.world(.25, (.95, .9, .82))
    light.area((-1.7, 3.6, 1.7), (-1.7, 0, 1.0), 220, (1, .95, .86), (2.4, 1.6))
    light.area((0, -3.6, 2.6), (0, 0, 1), 60, (1, .93, .86), (5, 2))
    env.finish_look()


builders["env_teahouse"] = teahouse
