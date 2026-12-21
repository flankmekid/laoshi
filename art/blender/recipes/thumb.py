"""Catalogue thumbnail for one room item: --set item=lamp. Same angle and light for every item."""


def thumbnail():
    item = choices["item"]
    section("item")
    if item == "desk":
        writing_desk(1.66, .66, .8, drawers=2, panels=False)
    elif item == "seat":
        stool("rust")
    elif item == "bed":
        single_bed("sage")
    elif item == "books":
        inner, bays = bookcase(.98, .32, 2.04, shelves=5, plinth=.08)
        for row, ((z, clear), fill) in enumerate(zip(bays, (1, .72, 1, .5, .8))):
            shelf_of_books(-inner / 2, inner / 2, -.125, z, clear, ("player", row), fill)
        pile(inner * .34, 0, bays[1][0], 3, "player")
    elif item == "lamp":
        paper_lamp()
    elif item == "rug":
        round_rug()
    elif item == "scroll":
        with place(0, 0, 1):
            scroll()
    elif item == "plant":
        potted_plant()
    elif item == "tea":
        tea_set()
    elif item == "renovation_trim":
        with place(0, .1, -1.0):  # a corner of the timber frame and casing, as the upgrade reads in the room
            window(0, 1.2, 1.0, 2.2, 2, finish="walnut", grow=.0035, glazed=False)
            for sign in (-1, 1):
                box(sign * .636, -.011, 1.636, .072, .022, 1.272, "walnut", .0025, grain="z")
            box(0, -.011, 2.236, 1.344, .022, .072, "walnut", .0025)
        moulding((.7, -.05, 0), (-.7, -.05, 0), TALL_SKIRTING, "walnut", "Skirting")


builders["thumb"] = thumbnail
