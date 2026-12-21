"""Yue's study, after study-landscape.jpg. The middle stays clear for her to stand in.

View P is staged on its own after study-portrait.jpg: the desk slides forward under the window
and a narrower bookcase stands close to the left. --set shot=window looks out of the window instead,
for the p01 window memory.
"""


def study():
    portrait = opts.view == "P"
    if choices.get("shot") == "window":
        look_from("V", (-.55, -.05, 1.42), 26., 0., .04, math.pi / 2)
    dy = -.45 if portrait else 0  # the portrait desk sits nearer the camera
    section("shell")
    opening = shell("left", centre=0, width=3.0, columns=5)
    light.room(opening)
    framed_by.append("shell")

    section("desk", (-1.65, -.42 + dy, 0), "learn")
    with place(-1.65 - (.03 if portrait else 0), -.42 + dy, 0, turn=math.pi / 2):
        writing_desk(2.44, .92, .8)

    section("seat", (-1.02, -.5 + dy, 0))
    with place(-1.02, -.5 + dy, 0, turn=math.pi / 2 - .16):
        side_chair("navy")

    section("journal", (-1.55, -.2 + dy, .8), "reading", on="desk")
    with place(-1.55, -.2 + dy, .8, turn=math.pi / 2 + .2):
        open_notebook()
    with place(-1.6, .2 + dy, .8, turn=1.2):
        pencil()

    section("mug", (-1.72, -.52 + dy, .8), "keepsake", on="desk")
    with place(-1.72, -.52 + dy, .8, turn=.5):
        mug()

    shelf = (-.93, 1.26) if portrait else (1.07, 1.76)
    section("books", (shelf[0], 1.48, 0), "library")
    with place(shelf[0], 1.48, 0):
        inner, bays = bookcase(shelf[1], .34, 1.08, plinth=.14)
        for row, (z, clear) in enumerate(bays):
            shelf_of_books(-inner / 2, inner / 2, -.135, z, clear, ("yue", row))
    light.pool((-1.72, -.35 + dy, 1.75), (-1.66, -.3 + dy, .8), 20)


builders["yue"] = study
