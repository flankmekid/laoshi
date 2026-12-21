"""The player's first studio: a bed, a desk under the window, and room for gifts."""


def studio():
    section("shell")
    opening = shell("back", centre=0, width=1.96, low=1.0, high=2.58)
    light.room(opening)
    with place(-1.56, BACK, 2.2):
        scroll()

    section("rug", (.15, -.5, 0))
    with place(.15, -.5, 0, turn=.4):
        round_rug()

    section("desk", (0, 1.31, 0), "learn")
    with place(0, 1.31, 0):
        writing_desk(1.66, .66, .8, drawers=2, panels=False)

    section("lamp", (-.62, 1.38, .8), "lighting", on="desk")
    with place(-.62, 1.38, .8):
        paper_lamp()

    section("tea", (.34, 1.27, .8), "keepsake", on="desk")
    with place(.34, 1.27, .8, turn=-.05):
        tea_set()

    section("books", (1.62, 1.49, 0), "library")
    with place(1.62, 1.49, 0):
        inner, bays = bookcase(.98, .32, 2.04, shelves=5, plinth=.08)
        fills = (1, .72, 1, .5, .8)
        for row, ((z, clear), fill) in enumerate(zip(bays, fills)):
            shelf_of_books(-inner / 2, inner / 2, -.125, z, clear, ("player", row), fill)
        pile(inner * .34, 0, bays[1][0], 3, "player")
        with place(inner * .22, -.04, bays[3][0]):
            bud_vase()

    section("plant", (1.72, -.95, 0), "water")
    with place(1.72, -.95, 0, turn=.6):
        potted_plant()

    section("seat", (.06, .74, 0))
    with place(.06, .74, 0, turn=.3):
        stool("rust")

    section("bed", (-1.58, .62, 0), "lighting")
    with place(-1.58, .62, 0):
        single_bed("sage")
    light.pool((-.62, 1.1, 1.25), (-.5, -.6, .2), 26, .4)  # what the paper lamp throws into the room


builders["player"] = studio
