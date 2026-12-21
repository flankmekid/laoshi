"""Experimental: the v2.4 studio plus catalogue items, a curtain, animation anchors and atmospheres.

Builds exactly the studio recipe first, so every v2.4 section keeps its place and framing.
--set atmosphere=sunset (see extra/weather.py) changes the window view and the light.
"""
import stage as _stage
from extra import catalog, weather

exec(compile((Path(_stage.__file__).parent / "recipes/studio.py").read_text(encoding="utf-8"), "studio.py", "exec"))

SOCKETS = {  # socket: (x, y, z, turn, host)
    "desk.back_center": (0, 1.31, 0, 0, "shell"),
    "seat.desk_front": (.06, .74, 0, .3, "shell"),
    "bed.left": (-1.58, .62, 0, 0, "shell"),
    "rug.center": (.15, -.5, 0, 0, "shell"),
    "plant.floor_left": (*PLANT["floor_left"][:2], 0, PLANT["floor_left"][2], "shell"),
    "plant.floor_right": (*PLANT["floor_right"][:2], 0, PLANT["floor_right"][2], "shell"),
    "lamp.desk_left": (*LAMP["desk_left"], .8, 0, "desk.back_center"),
    "lamp.desk_right": (*LAMP["desk_right"], .8, 0, "desk.back_center"),
    "decor.desk_left": (*TEA["desk_left"], .8, .05, "desk.back_center"),
    "decor.desk_right": (*TEA["desk_right"], .8, -.05, "desk.back_center"),
}
CATEGORY_SOCKET = {"desk": "desk", "seat": "seat", "bed": "bed", "rug": "rug", "plant": "plant", "lamp": "lamp",
                   "decor": "decor"}
CURTAIN = (1.26, 2.68)  # half-span of the rod, rod height
DRAWN = 1.1  # panel centres, gathered beside the 1.96 m window (the bookcase starts at 1.22)


def anchor(name, point):
    section(f"anchor.{name}", tuple(point), "fx")


def studio_plus():
    weather.prepare(choices.get("atmosphere"))
    studio()
    weather.finish(choices.get("atmosphere"), _stage.opening)

    section("curtain.window", (0, BACK - .05, CURTAIN[1]), "inspect")
    sweep([(-CURTAIN[0] - .08, BACK - .05, CURTAIN[1]), (CURTAIN[0] + .08, BACK - .05, CURTAIN[1])], .022, .022,
          "walnut", square=2, sides=16, name="Curtain rod")
    for sign in (-1, 1):
        sweep([(sign * (CURTAIN[0] + .08), BACK - .05, CURTAIN[1]), (sign * (CURTAIN[0] + .08), BACK, CURTAIN[1])],
              .012, .012, "brass", square=2, sides=10, name="Bracket")
        with place(sign * DRAWN, BACK, CURTAIN[1]):
            catalog.curtain(width=.2)

    for item, (build, category, sockets) in catalog.ITEMS.items():
        for socket in sockets:
            key = f"{'scroll' if category == 'scroll' else CATEGORY_SOCKET[category]}.{socket}"
            if category == "scroll":
                where = SCROLL[socket]
                section(f"{item}.{socket}", (where["x"], where["y"], where["z"] - .42), "inspect")
                with place(**where):
                    build()
                continue
            x, y, z, turn, host = SOCKETS[key]
            section(f"{item}.{socket}", (x, y, z), "inspect", on=host)
            with place(x, y, z, turn=turn):
                build()

    # Points for runtime animation. They have no geometry, only a position on the canvas.
    for socket, (x, y) in TEA.items():
        with place(x, y, .8, turn=-.05 if x > 0 else .05):
            with place(.0, .062, .033, turn=.32):
                anchor(f"steam.tea.{socket}.spout", world_point((-.129, 0, .121)))
                anchor(f"steam.tea.{socket}.lid", world_point((0, 0, .16)))
    for socket, (x, y) in LAMP.items():
        anchor(f"glow.lamp.{socket}", (x, y, .8 + .29))
    for socket, (x, y, _) in PLANT.items():
        anchor(f"sway.plant.{socket}.pivot", (x, y, .22))
        anchor(f"sway.plant.{socket}.crown", (x, y, .62))
    for sign, side in ((-1, "left"), (1, "right")):
        anchor(f"curtain.rod.{side}", (sign * CURTAIN[0], BACK - .05, CURTAIN[1]))
        anchor(f"curtain.hem.{side}", (sign * DRAWN, BACK - .07, CURTAIN[1] - 1.82))
    o = _stage.opening
    up = Vector((0, 0, 1))
    corners = [o.centre + o.along * s * o.width / 2 + up * v * o.height / 2 for s, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k, p in enumerate(corners):
        anchor(f"window.{k}", p)
    # Where the low sun through the window lands on the floor: the zone for drifting dust.
    toward = o.inward + o.along * .42 - Vector((0, 0, .62))
    for k, p in enumerate(corners):
        t = p.z / -toward.z
        anchor(f"dust.floor.{k}", p + toward * t)


builders["studio_plus"] = studio_plus
