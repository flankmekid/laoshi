"""Future story environment: a small, cosy bar in the evening, where the musician plays.

Dark timber counter with stools, a lit back bar of bottles, low warm pendants, exposed brick, a
corner stage with a stool, a mic stand and a small amplifier. Signs stay blank.
"""
from extra import env, refs

SHOTS = {  # --set shot=wide|stage|counter
    "wide": {"V": ((.4, -3.6, 1.45), 24., 0., .04, .1), "P": ((.2, -3.4, 1.4), 28., 0., .08, .08)},
    "stage": {"V": ((-.6, -1.2, 1.3), 28., 0., .02, .62), "P": ((-.6, -1.0, 1.3), 30., 0., .05, .62)},
    "counter": {"V": ((1.4, -.4, 1.25), 26., 0., .06, 0.), "P": ((1.4, -.3, 1.25), 28., 0., .1, 0.)},
}


def bar():
    refs.install()
    for view, eye in SHOTS[choices.get("shot", "wide")].items():
        look_from(view, *eye)
    section("room")
    env.room_box(-3.6, 3.6, -4.2, 2.8, 3.0, wall=("#3b2f2a", "cover"), floor="plank", ceiling=("#2a2420", "cover"))
    r = rng("brick")
    for row in range(30):  # brick back wall
        for k in range(26):
            x = -3.55 + k * .28 + (row % 2) * .14
            if x > 3.5:
                continue
            tone = r.choice(("#7a4a3a", "#6e4234", "#83503f", "#5f3a2e"))
            box(x, 2.82, .05 + row * .1, .26, .04, .085, (tone, "cover"), .004)
    section("bar", (1.2, .9, 0), "order")
    box(1.3, .9, .52, 3.6, .6, 1.04, ("#3a2a22", "cover"), .01)
    box(1.3, .8, 1.07, 3.8, .78, .05, "walnut", .006)
    sweep([(-.6, .42, .25), (3.2, .42, .25)], .04, .04, "brass", square=2, sides=12, name="Foot rail")
    for k in range(5):
        with place(-.3 + k * .8, .05, 0, turn=k):
            stool("rust")
    for z in (1.5, 1.95, 2.4):  # back bar shelves with bottles, lit from below
        box(1.3, 2.6, z, 3.6, .3, .03, "walnut", .003)
        for j in range(16):
            colour = r.choice((("#3d5a3a", "cover"), ("#7a5a2a", "cover"), ("#2f3e52", "cover"), ("#8c6a3f", "cover")))
            h = r.uniform(.24, .34)
            lathe([(0, 0), (.035, 0), (.037, h * .6), (.014, h * .8), (.012, h), (0, h)], colour,
                  at=(-.4 + j * .22, 2.6, z + .015), segments=14, name="Bottle")
        light.area((1.3, 2.5, z + .02), (1.3, 2.6, z + .5), 25, (1, .7, .4), (3.4, .06))
    box(1.3, 2.75, 2.85, 1.4, .04, .3, ("#1e1a18", "cover"), .004)  # blank sign
    section("stage", (-2.6, 1.6, 0), "listen")
    box(-2.6, 1.8, .1, 1.8, 1.8, .2, ("#2a2420", "cover"), .01)
    with place(-2.6, 1.8, .2):
        stool("navy")
    sweep([(-2.1, 1.4, .2), (-2.1, 1.4, 1.55)], .02, .02, "ink", square=2, sides=10, name="Mic stand", up=(1, 0, 0))
    lathe([(0, 0), (.025, .02), (.025, .09), (0, .11)], "steel", at=(-2.1, 1.4, 1.55), segments=16, name="Mic")
    box(-3.15, 2.2, .45, .5, .3, .5, ("#2b2b2b", "cover"), .02)
    with place(-2.95, 1.55, .2, turn=.4):  # acoustic guitar on its stand
        b = Builder()
        body = [(.0, -.24), (.17, -.2), (.2, -.05), (.13, .07), (.15, .2), (.1, .3), (0, .32)]
        pts = [(x, z) for x, z in body] + [(-x, z) for x, z in reversed(body[1:-1])]
        b.prism(pts, -.05, .05, ("#b7834f", "cover"))
        b.build("Guitar", bevel=.01, matrix=Matrix.Translation((0, 0, .5)) @ Matrix.Rotation(-1.4, 4, "X"))
        sweep([(0, .03, .82), (0, .2, 1.35)], .05, .025, ("#3a2a22", "cover"), square=3, name="Neck")
        for a in (-.5, .5, 3.14):
            sweep([(0, 0, .45), (.25 * math.sin(a), .25 * math.cos(a), 0)], .015, .015, "ink", square=2, sides=6, name="Stand")
    for k in range(3):  # blank framed posters on the brick
        box(-1.8 + k * .9, 2.76, 1.8, .55, .03, .75, ("#1e1a18", "cover"), .005)
        box(-1.8 + k * .9, 2.74, 1.8, .47, .01, .67, (("#7a5a4a", "#4a5a6a", "#6a6a4a")[k], "cover"), 0)
    for x in (.2, 1.0, 2.2):  # glasses and coasters along the counter
        box(x, .7, 1.098, .1, .1, .004, ("#d9cdb8", "cover"), .001)
        lathe([(0, 0), (.035, 0), (.04, .12), (.036, .125), (0, .02)], "glass", at=(x, .7, 1.1), segments=20, name="Glass")
    for k in range(3):  # beer taps
        sweep([(2.6 + k * .14, 1.05, 1.1), (2.6 + k * .14, 1.05, 1.42), (2.6 + k * .14, .92, 1.42)], .022, .022, "steel",
              square=2, sides=10, name="Tap")
    light.lamp("SPOT", (-2.6, .4, 2.9), 480, (1, .78, .55), (-2.6, 1.8, .6), spot_size=math.radians(40),
                            spot_blend=.6)
    section("lamps")
    for x in (.1, 1.3, 2.5):
        env.pendant((x, .8, 3.0), drop=.9, shade=("#8c6a3f", "cover"), radius=.12, energy=70)
    for x, y in ((-1.4, -1.4), (.8, -1.9)):
        with place(x, y, 0):
            env.round_table(.32, .74, top="walnut", leg="ink")
            lathe([(0, 0), (.035, 0), (.036, .06), (.02, .08), (.02, .11), (0, .11)], ("#d9cdb8", "cover"),
                  at=(0, 0, .74), name="Candle")
        light.lamp("POINT", (x, y, .9), 3, (1, .6, .3))
    light.world(.12, (.36, .34, .4))
    light.area((.5, -2.5, 2.8), (.5, 1, .8), 60, (1, .72, .48), (4, 2))  # warm spill from the room behind
    env.finish_look()


builders["env_bar"] = bar
