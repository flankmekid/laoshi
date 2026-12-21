"""Hangzhou blockout for the Stories map: West Lake, the campus, the player's studio, Yue's study,
and one unknown silhouette. Each landmark is its own section, so its anchor lands in the manifest.
Flat colour only: an illustrated finish goes over it (queue G02.map).
"""


def blob(points, z, h, finish, name):
    b = Builder()
    outline = [(x, y) for x, y in curve(points + points[:1], 90)][:-1]
    b.prism(outline, z, z + h, finish)
    return b.build(name, bevel=min(.02, h / 3))


def blocks(cx, cy, w, d, count, seed, tall=(.08, .2), finish="plaster", roof="#59616a"):
    r = rng("map", seed)
    for _ in range(count):
        x, y = cx + r.uniform(-w / 2, w / 2), cy + r.uniform(-d / 2, d / 2)
        bw, bd, bh = r.uniform(.08, .16), r.uniform(.08, .14), r.uniform(*tall)
        box(x, y, bh / 2, bw, bd, bh, finish, .004)
        box(x, y, bh + .008, bw + .01, bd + .01, .016, (roof, "cover"), .003)


def hangzhou():
    section("ground")
    box(0, 0, -.02, 6.4, 6.4, .04, ("#d9cdb8", "paper"), .01)
    blob([(-2.4, 1.9), (-1.3, 2.6), (.2, 2.2), (.4, 1.0), (-.2, -.4), (-1.0, -1.2), (-2.3, -.9), (-2.8, .4)],
         -.005, .01, ("#8fa89c", "liquid"), "West Lake")
    for i, (x0, y0, x1, y1) in enumerate([(-3, -1.7, 3, -1.55), (.65, -3, .8, 3), (.8, .9, 3, 1.02), (-3, -2.6, .7, -2.45)]):
        box((x0 + x1) / 2, (y0 + y1) / 2, .004, abs(x1 - x0), abs(y1 - y0), .008, ("#efe6d8", "paper"), .002)
    blob([(-3.1, 2.8), (-2.5, 3.1), (-1.6, 3.0), (-2.2, 2.6)], 0, .22, "leaf_dark", "Hills")
    blob([(-3.1, -.4), (-2.9, .6), (-3.15, 1.4)], 0, .16, "leaf_dark", "Hills")
    r = rng("map trees")
    for _ in range(70):
        x, y = r.uniform(-3, 3), r.uniform(-3, 3)
        if -2.9 < x < .5 and -1.3 < y < 2.6:
            continue
        lathe([(0, 0), (.05, .02), (.06, .06), (.04, .1), (0, .12)], r.choice(("leaf", "leaf_dark")), (x, y, 0),
              segments=12, name="Tree")
    blocks(2.0, -2.3, 2.0, 1.0, 18, "east")
    blocks(-1.4, -2.3, 1.8, .9, 12, "south")

    section("campus", (1.9, 1.9, 0), "chapter")
    box(1.9, 1.9, .006, 1.8, 1.6, .012, ("#a9b08f", "cover"), .004)
    for x, y, w, d in ((1.5, 2.3, .5, .22), (2.3, 2.3, .45, .22), (1.9, 1.55, .7, .2)):
        box(x, y, .09, w, d, .18, "plaster", .006)
        box(x, y, .19, w + .02, d + .02, .02, ("#59616a", "cover"), .004)
    box(1.9, 1.08, .06, .3, .04, .12, "stone", .004)  # the gate

    section("studio", (1.6, -.4, 0), "home")
    box(1.6, -.4, .12, .26, .2, .24, ("#c9b9a6", "cover"), .006)
    box(1.6, -.4, .25, .28, .22, .02, ("#59616a", "cover"), .004)

    section("yue_study", (-.6, -2.05, 0), "story")
    box(-.6, -2.05, .1, .24, .18, .2, "plaster", .006)
    box(-.6, -2.05, .21, .26, .2, .02, ("#59616a", "cover"), .004)

    section("unknown", (2.6, -1.0, 0), "locked")
    blob([(2.35, -1.2), (2.85, -1.2), (2.85, -.8), (2.35, -.8)], 0, .16, ("#6b6763", "cover"), "Unknown")

    light.world(.9, (.93, .92, .91))
    sun = light.lamp("SUN", (0, 0, 5), 2.6, (1, .96, .9), (1.5, 1, 0))
    sun.data.angle = math.radians(12)


builders["hangzhou_map"] = hangzhou
