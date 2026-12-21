"""Future story environment: a lakeside path inspired by West Lake, a soft grey afternoon (a04).

Flagstone path and a low stone rail along the water, weeping willows, a pavilion on a spit,
a distant causeway with an arched bridge and layered hills in the haze. No specific landmark.
"""
from extra import env, refs

SHOTS = {  # --set shot=wide|bench|pavilion
    "wide": {"V": ((-1.0, -6.0, 1.6), 24., 0., .06, -.25), "P": ((-1.0, -6.0, 1.6), 30., 0., .1, -.25)},
    "bench": {"V": ((2.6, -5.3, 1.3), 30., 0., .02, .65), "P": ((2.4, -5.0, 1.3), 30., 0., .05, .65)},
    "pavilion": {"V": ((1.2, -3.8, 1.6), 36., 0., .06, -.41), "P": ((1.2, -3.8, 1.6), 36., 0., .1, -.41)},
}


def lakeside():
    refs.install()
    for view, eye in SHOTS[choices.get("shot", "wide")].items():
        look_from(view, *eye)
    section("path")
    r = rng("lake path")
    for i in range(-20, 21):
        for j in range(4):
            box(i * .7 + (j % 2) * .3, -4.4 + j * .6, .03, .68, .58, .06 + r.uniform(-.01, .01),
                ("#b4ada2" if (i + j) % 3 else "#a69f93", "cover"), .02)
    box(0, -12, -.06, 60, 14, .1, ("#7d8a6a", "cover"), 0)  # lawn behind the path
    section("rail", (0, -2.0, 0))
    for i in range(-14, 15):
        x = i * 1.0
        box(x, -2.0, .35, .16, .16, .7, "stone", .02)
        box(x, -2.0, .72, .22, .22, .06, "stone", .02)
    box(0, -2.0, .55, 29, .1, .08, "stone", .01)
    box(0, -2.0, .2, 29, .08, .06, "stone", .01)
    box(0, -1.85, -.2, 29, .3, .5, ("#8e897f", "cover"), .02)  # embankment
    section("furniture", (.5, -2.7, 0), "sit")
    for x in (-6.5, .5, 7.0):  # benches facing the water
        with place(x, -2.75, 0):
            for sx in (-1, 1):
                box(sx * .7, 0, .22, .06, .4, .44, ("#3f4446", "cover"), .01)
            for k in range(4):
                box(0, -.15 + k * .1, .46, 1.6, .08, .03, timber_bench(), .004)
            for k in range(3):
                box(0, .22, .6 + k * .12, 1.6, .03, .08, timber_bench(), .004, rot=(.25, 0, 0))
    with place(1.0, -2.85, .5, turn=1.4):  # the umbrella left on the bench
        sweep([(0, 0, 0), (.85, 0, .02)], .03, .03, ("#2f4a5e", "fabric"), square=2, sides=12, name="Umbrella")
        sweep([(.85, 0, .02), (.95, 0, .02), (.97, .05, .02)], .012, .012, ("#3a2a22", "cover"), square=2, sides=8,
              name="Handle")
    for x in (-10, -3.0, 4.0, 11):  # lamp posts along the path
        sweep([(x, -4.9, 0), (x, -4.9, 3.0)], .09, .09, ("#2f3437", "cover"), square=2, sides=12, name="Lamp post", up=(1, 0, 0))
        lathe([(0, 0), (.16, .05), (.18, .3), (.1, .4), (0, .42)], ("#e9e2cf", "cover"), at=(x, -4.9, 3.0),
              segments=16, name="Lamp globe")
    box(-8.5, -5.2, .5, .9, .3, 1.0, ("#8f8a80", "cover"), .04)  # blank stone marker for a place name

    section("water")
    env.water(-80, 80, -1.7, 90)
    section("willows")
    for k, (x, y) in enumerate(((-4.5, -3.2), (3.8, -3.4), (9.5, -3.0))):
        with place(x, y, 0, turn=k * 1.3):
            env.willow(5.2 + k * .4, k)
    section("pavilion", (7, 9, 0))
    with place(7.5, 11, 0):
        box(0, -2, -.1, 9, 9, .5, ("#7d8a6a", "cover"), .2)  # the spit it stands on
        box(0, 0, .15, 4.2, 4.2, .3, "stone", .03)
        for sx in (-1, 1):
            for sy in (-1, 1):
                sweep([(sx * 1.7, sy * 1.7, .3), (sx * 1.7, sy * 1.7, 2.9)], .2, .2, ("#7c3b2e", "cover"), square=2,
                      sides=12, name="Column", up=(1, 0, 0))
        box(0, 0, 3.0, 4.0, 4.0, .2, ("#7c3b2e", "cover"), .02)
        b = Builder()
        for a in range(4):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            def corner(u):
                return (c * 2.6 - s * 2.6 * u, s * 2.6 + c * 2.6 * u)
            b.patch([(*corner(-1), 3.1), (*corner(1), 3.1), (0, 0, 4.6)], [(0, 1, 2)], [(0, 0)] * 3, ("#3f454b", "cover"))
        b.build("Pavilion roof", smooth=30)
        lathe([(0, 0), (.12, .05), (.04, .5), (0, .55)], ("#3f454b", "cover"), at=(0, 0, 4.55), name="Finial")
    section("distance")
    for k in range(-6, 7):  # a low causeway with trees and an arched bridge
        with place(k * 3.2 - 6, 38 + k * .4, 0, scale=1.4):
            env.willow(4, 20 + k)
    box(-6, 38, .2, 42, 2, .4, ("#8f9a8a", "cover"), .02)
    arc = [(-1.5 + 3 * t - 6, 38.2, .3 + 1.4 * math.sin(math.pi * t)) for t in (k / 24 for k in range(25))]
    sweep(arc, .5, .35, ("#b9b3a8", "cover"), up=(0, 1, 0), square=3, name="Bridge")
    env.hills(75, "6f8279", .45, [(-90, 4), (-60, 12), (-35, 8), (-15, 16), (5, 10), (30, 18), (55, 9), (90, 5)])
    env.hills(95, "7f918c", .7, [(-90, 8), (-50, 18), (-20, 12), (15, 22), (45, 14), (90, 10)])
    for k in range(3):
        with place(-8 + k * 7, 18 + k * 6, 0, turn=.3 * k):
            b = Builder()
            b.grid([[(x, y * (1 - abs(x) / 1.6) * .5, .15 + .2 * (abs(x) / 1.6) ** 2) for y in (-1, 1)]
                    for x in (-1.6, -.8, 0, .8, 1.6)], ("#4a3a30", "cover"))
            b.build("Boat", smooth=60)
    env.sky("a9b4bc", "dfe3e3", 1.25)
    env.outdoors(.6, (.95, .96, 1), (40, 0, -20), world=(1.1, (.88, .9, .92)), angle=20)



def timber_bench():
    return ("#7a5a42", "cover")


builders["env_lakeside"] = lakeside
