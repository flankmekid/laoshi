"""The player's desk on its own."""
def desk():
    section("item")
    writing_desk(1.66, .66, .8, drawers=2, panels=False)


builders["desk"] = desk
