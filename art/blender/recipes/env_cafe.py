"""Future story environment: the university café on a bright autumn morning (a02).

A long window wall on the campus, a walnut counter with a pastry case and an espresso machine,
round tables, a blank menu board for app text, pendant lamps and a bookcase of left-behind books.
"""
from extra import catalog, env, refs

SHOTS = {  # --set shot=wide|counter|window
    "wide": {"V": ((1.6, -3.8, 1.5), 24., 0., .04, .18), "P": ((1.2, -3.6, 1.45), 28., 0., .08, .15)},
    "counter": {"V": ((.3, -.8, 1.5), 28., 0., .03, -.72), "P": ((.4, -.6, 1.5), 30., 0., .06, -.72)},
    "window": {"V": ((-2.0, -1.4, 1.15), 26., 0., .06, -.09), "P": ((-2.0, -1.3, 1.15), 28., 0., .1, -.09)},
}


def cafe():
    refs.install()
    for view, eye in SHOTS[choices.get("shot", "wide")].items():
        look_from(view, *eye)
    section("room")
    env.room_box(-4.0, 4.0, -4.5, 3.0, 3.2, wall=("#e6e0d6", "cover"), floor="plank",
                 openings=((-3.6, .4, .5, 2.8),))
    for k in range(5):  # window mullions
        box(-3.6 + k * 1.0, 3.05, 1.65, .06, .1, 2.3, "ink", .004)
    box(-1.6, 3.05, .5, 4.0, .12, .06, "ink", .004)
    box(-1.6, 3.05, 2.8, 4.0, .12, .06, "ink", .004)
    panel([(-3.6, 3.1, .5), (.4, 3.1, .5), (.4, 3.1, 2.8), (-3.6, 3.1, 2.8)], "glass", "Glass")
    with place(-2.0, 8, 0, scale=1.8):
        __import__("outdoors").plane_tree(None)
    box(-2, 20, 4, 30, 2, 8, ("#e2ddd2", "cover"), .03)
    env.sky("8fb0cf", "e6ebec", 1.4, y=40)
    section("counter", (2.4, 1.6, 0), "order")
    box(2.6, 1.7, .5, 2.6, .7, 1.0, "walnut", .004)
    box(2.6, 1.7, 1.02, 2.7, .78, .04, ("#e8e2d8", "cover"), .004)
    box(1.9, 1.62, 1.22, .8, .5, .36, "glass", .004)  # pastry case
    for k in range(4):
        lathe([(0, 0), (.05, .01), (.055, .03), (0, .045)], ("#c58a4f", "cover"), at=(1.65 + k * .17, 1.6, 1.06),
              segments=16, name="Pastry")
    box(3.3, 1.75, 1.25, .55, .45, .42, "steel", .02)  # espresso machine
    box(3.3, 1.5, 1.12, .4, .06, .08, "ink", .004)
    box(2.6, 2.95, 2.1, 1.6, .04, .9, ("#2f3437", "cover"), .01)  # blank menu board
    section("tables", (-1.2, -.4, 0), "sit")
    for k, (x, y) in enumerate(((-2.6, 1.6), (-.8, 1.6), (-2.6, -.3), (-.6, -.5), (1.0, -1.6))):
        with place(x, y, 0):
            env.round_table()
            with place(.1, 0, .74, turn=k):
                mug()
            if k % 2 == 0:  # a closed laptop and a notebook, someone's seat saved
                box(-.12, .05, .755, .32, .22, .015, ("#8a8d90", "cover"), .004, rot=(0, 0, .2 * k))
            else:
                with place(-.1, .02, .74, turn=.5 + k):
                    open_notebook()
        for j in range(2):
            with place(x + (.55 if j else -.55), y - .1, 0, turn=(math.pi / 2 if j else -math.pi / 2) + .2 * k):
                side_chair("rust" if k % 2 else "slate")
    section("lamps")
    for x, y in ((-2.6, 1.6), (-.8, 1.6), (-2.6, -.3), (-.6, -.5), (2.6, 1.7)):
        env.pendant((x, y, 3.2), drop=1.1, energy=12)
    with place(3.7, -1.5, 0, turn=-math.pi / 2):
        inner, bays = bookcase(1.4, .32, 2.0, shelves=5, plinth=.08)
        for row, (z, clear) in enumerate(bays):
            shelf_of_books(-inner / 2, inner / 2, -.125, z, clear, ("cafe", row), .8)
    with place(3.6, .6, 0):
        catalog.pothos()
    for k in range(4):  # herbs on the window sill
        with place(-3.3 + k * 1.0, 3.0, .5, scale=.45):
            potted_plant(stage="growing")
    sweep([(3.6, -3.6, 0), (3.6, -3.6, 1.75)], .025, .025, "walnut", square=2, sides=10, name="Coat stand", up=(1, 0, 0))
    for a in range(4):
        sweep([(3.6, -3.6, 1.6), (3.6 + .18 * math.cos(a * 1.57), -3.6 + .18 * math.sin(a * 1.57), 1.7)], .012, .012,
              "walnut", square=2, sides=8, name="Hook")
    box(3.6, -3.45, 1.25, .36, .14, .7, ("#56695d", "fabric"), .03)  # a coat left behind
    with place(0.4, 2.2, 0, turn=.2):  # blank chalk A-board by the counter
        box(0, 0, .45, .5, .03, .7, ("#2f3437", "cover"), .005, rot=(.12, 0, 0))
        box(0, .16, .45, .5, .03, .7, "walnut", .005, rot=(-.12, 0, 0))
    light.world(.5, (.93, .94, .96))
    light.area((-1.6, 3.4, 1.65), (-1.2, 0, 1.0), 380, (.95, .97, 1), (4.0, 2.3))
    sun = light.lamp("SUN", (0, 0, 20), 2.2, (1, .94, .84))
    sun.rotation_euler = (math.radians(50), 0, math.radians(200))
    env.finish_look()


builders["env_cafe"] = cafe
