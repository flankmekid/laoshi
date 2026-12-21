"""The player's studio for v2.4: starter furniture, and every socket an item can occupy.

Each section is one placement: `item.socket`, with `.stage` for the plant. produce.py decides
which of them appear together. A section never assumes its neighbours are present.
"""
LAMP = {"desk_left": (-.62, 1.38), "desk_right": (.6, 1.4)}
TEA = {"desk_left": (-.36, 1.27), "desk_right": (.34, 1.27)}
PLANT = {"floor_right": (1.72, -.95, .6), "floor_left": (-1.52, -1.2, 2.2)}
SCROLL = {"wall_back": dict(x=-1.56, y=BACK, z=2.2), "wall_left": dict(x=LEFT, y=.3, z=2.2, turn=math.pi / 2)}
ARRIVAL = {  # scene cameras for the key handover, looking at the back wall from the open side
    "V": ((.05, -3.9, 1.42), 30., 0., -.02),
    "P": ((.3, -3.9, 1.38), 56., -.03, .02),
}


def studio():
    for view, eye in ARRIVAL.items():
        look_from(view, *eye)
    section("shell")
    opening = shell("back", centre=0, width=1.96, low=1.0, high=2.58)
    light.room(opening)
    framed_by.append("shell")

    section("renovation_trim", (0, BACK, 1.79), "inspect")
    renovation_trim(opening)

    for socket, where in SCROLL.items():
        section(f"scroll.{socket}", (where["x"], where["y"], where["z"] - .42), "inspect")
        with place(**where):
            scroll()

    section("rug.center", (.15, -.5, 0), "inspect")
    with place(.15, -.5, 0, turn=.4):
        round_rug()

    section("bed.left", (-1.58, .62, 0), "lighting")
    with place(-1.58, .62, 0):
        single_bed("sage")

    section("desk.back_center", (0, 1.31, 0), "learn")
    with place(0, 1.31, 0):
        writing_desk(1.66, .66, .8, drawers=2, panels=False)

    for socket, (x, y) in LAMP.items():
        section(f"lamp.{socket}", (x, y, .8), "lighting", on="desk.back_center")
        with place(x, y, .8):
            paper_lamp(throw=26)

    for socket, (x, y) in TEA.items():
        section(f"tea.{socket}", (x, y, .8), "keepsake", on="desk.back_center")
        with place(x, y, .8, turn=-.05 if x > 0 else .05):
            tea_set()

    section("books.right", (1.62, 1.49, 0), "notebook")
    with place(1.62, 1.49, 0):
        inner, bays = bookcase(.98, .32, 2.04, shelves=5, plinth=.08)
        fills = (1, .72, 1, .5, .8)
        for row, ((z, clear), fill) in enumerate(zip(bays, fills)):
            shelf_of_books(-inner / 2, inner / 2, -.125, z, clear, ("player", row), fill)
        pile(inner * .34, 0, bays[1][0], 3, "player")
        with place(inner * .22, -.04, bays[3][0]):
            bud_vase()

    section("seat.desk_front", (.06, .74, 0), "inspect")
    with place(.06, .74, 0, turn=.3):
        stool("rust")

    for socket, (x, y, turn) in PLANT.items():
        for growth in PLANT_STAGES:
            section(f"plant.{socket}.{growth}", (x, y, 0), "water")
            with place(x, y, 0, turn=turn):
                potted_plant(stage=growth)


builders["studio"] = studio
