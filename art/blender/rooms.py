"""Architecture: floor, cutaway walls, trim and the window with its recess."""
import math
from types import SimpleNamespace

from mathutils import Vector

from geo import Builder, box, moulding, panel, rng, sweep
import outdoors
import stage
from stage import backstage, opts, perspective, place

LEFT, RIGHT, FRONT, BACK = -2.14, 2.2, -1.73, 1.67  # inner faces and the open edges
# The painted study has a taller ceiling than the cutaway, just out of frame.
HEIGHT = 3.3 if perspective else 2.9
THICK, FOOT = .22, -.035
SKIRTING = [(0, 0), (.016, 0), (.016, .082), (.012, .092), (.006, .098), (0, .1)]
TALL_SKIRTING = [(0, 0), (.022, 0), (.022, .012), (.019, .016), (.019, .118), (.023, .124), (.023, .134),
                 (.016, .142), (.008, .146), (0, .148)]


def floor():
    """Strip floor with staggered joints. Boards run with the back wall, like the reference."""
    r = rng("floor")
    width = .088
    y = BACK
    while y > FRONT + .005:
        w = min(width, y - FRONT)
        x, length = LEFT, r.uniform(.3, 1.2)
        while x < RIGHT - .001:
            if RIGHT - x - length < .3:
                length = RIGHT - x
            settle = r.uniform(-.0004, .0003)
            box(x + length / 2, y - w / 2, -.011 + settle, length - .0016, w - .002, .022, "plank", .0014)
            x += length
            length = r.uniform(.9, 1.8)
        y -= width
    depth = BACK + THICK - FRONT
    across = RIGHT - LEFT + THICK
    cx, cy = (RIGHT + LEFT - THICK) / 2, (FRONT + BACK + THICK) / 2
    box(cx, cy, -.029, across - .012, depth - .012, .013, "endgrain", .001)
    box(cx, cy, -.063, across, depth, .056, "cut", .003)


def wall(start, stop, opening=None):
    """Inner face on local y=0, outside towards +y. The cut faces show plaster in section."""
    if opening:
        x, w, z0, z1 = opening
        blocks = [(start, x - w / 2, FOOT, HEIGHT), (x + w / 2, stop, FOOT, HEIGHT),
                  (x - w / 2, x + w / 2, FOOT, z0), (x - w / 2, x + w / 2, z1, HEIGHT)]
    else:
        blocks = [(start, stop, FOOT, HEIGHT)]
    b = Builder()
    for x0, x1, z0, z1 in blocks:
        b.box(((x0 + x1) / 2, THICK / 2, (z0 + z1) / 2), (x1 - x0, THICK, z1 - z0), "plaster")
    b.build("Wall")
    box((start + stop) / 2, THICK / 2, HEIGHT + .002, stop - start, THICK, .004, "cut", 0)


def soffit(start, stop):
    """Shallow plaster band under the ceiling that catches a soft shadow below it."""
    box((start + stop) / 2, -.035, HEIGHT - .09, stop - start, .07, .18, "plaster", 0)
    box((start + stop) / 2, -.035, HEIGHT + .002, stop - start, .07, .004, "cut", 0)


def window(x, w, z0, z1, columns, transom=.78, finish="ink", grow=0., glazed=True):
    """Aluminium window set back in the wall: fixed lights above, sliding sashes below.

    With glazed=False and a little `grow` it builds only the frame, a size larger, so a timber
    version can sit over the original as a separate layer.
    """
    set_back, deep, bar = .06, .07, .066
    y = set_back + deep / 2
    middle = z0 + (z1 - z0) * transom

    def pane(cx, cz, sx, sz, at):
        if not glazed:
            return
        # One sheet. A thick pane would trap reflections and veil the view.
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        panel([(cx + i * sx / 2, at, cz + k * sz / 2) for i, k in corners], "glass", "Glass")

    def rail(cx, cz, sx, sz, at=y, d=deep, edge=.003):
        box(cx, at, cz, sx + 2 * grow, d + 2 * grow, sz + 2 * grow, finish, edge)["outside"] = True
    for sign in (-1, 1):
        rail(x + sign * (w / 2 - bar / 2), (z0 + z1) / 2, bar, z1 - z0)
    for cz in (z0 + bar / 2, z1 - bar / 2):
        rail(x, cz, w - 2 * bar, bar)
    out = (set_back + deep + THICK) / 2  # render lining outside the frame
    for sign in (-1, 1) if glazed else ():
        box(x + sign * (w / 2 - .003), out, (z0 + z1) / 2, .006, THICK - set_back - deep, z1 - z0, "cut",
            0)["outside"] = True
    inner = w - 2 * bar
    rail(x, middle, inner, .076)
    rail(x, middle - .036, inner, .012, y - .02, deep + .006, .002)
    rail(x, z0 + bar + .004, inner, .01, y - .012, .012, .001)  # sliding track
    step = inner / columns
    for i in range(1, columns):
        rail(x - inner / 2 + i * step, (middle + z1) / 2, .056, z1 - middle - .03)
    for i in range(columns):
        cx = x - inner / 2 + (i + .5) * step
        pane(cx, (middle + z1) / 2 - .01, step, z1 - middle - .05, y)
        at = y + (.016 if i % 2 else -.014)  # neighbours run in separate tracks
        sash, low, high = .046, z0 + bar + .006, middle - .03
        wide = step + .03
        for sign in (-1, 1):
            rail(cx + sign * (wide / 2 - sash / 2), (low + high) / 2, sash, high - low, at, .026)
        for cz, tall in ((low + .026, .052), (high - .018, .036)):
            rail(cx, cz, wide - 2 * sash, tall, at, .026)
        pane(cx, (low + high) / 2, wide - 2 * sash + .004, high - low - .08, at)
        if i % 2 == 0:
            handle, mid = cx + wide / 2 - sash / 2, (low + high) / 2
            rail(handle, mid - .07, .016, .12, at - .016, .006, .002)
            grip = [(handle, at - .018, mid - .115), (handle, at - .04, mid - .1),
                    (handle, at - .042, mid - .04), (handle, at - .018, mid - .025)]
            sweep(grip, .009 + grow, .009 + grow, "ink" if glazed else "brass", up=(1, 0, 0), square=3, sides=10)
    if not glazed:
        return
    # Stone sill in two lengths with a joint, running under the frame and past the reveal.
    for sign, length in ((-1, w * .55), (1, w * .45)):
        end = x + sign * (w / 2 + .035)
        box(end - sign * (length + .035) / 2, (set_back - .085) / 2, z0 - .018, length + .0335,
            set_back + .085, .036, "stone", .004)


def enclosure():
    """The missing ceiling and walls. Unseen, but daylight bounces off them as in a real room."""
    edge, front = RIGHT - .002, FRONT + .002  # just inside, so cut faces catch outside light
    sheets = [
        [(LEFT, front, HEIGHT), (edge, front, HEIGHT), (edge, BACK, HEIGHT), (LEFT, BACK, HEIGHT)],
        [(LEFT, front, 0), (edge, front, 0), (edge, front, HEIGHT), (LEFT, front, HEIGHT)],
        [(edge, front, 0), (edge, BACK, 0), (edge, BACK, HEIGHT), (edge, front, HEIGHT)],
    ]
    b = Builder()
    for corners in sheets:
        b.patch(corners, [(0, 1, 2, 3)], [(0, 0)] * 4, "unseen")
    ob = backstage(b.build("Unseen walls"))
    ob["unseen"] = True
    ob.visible_camera = False
    if perspective:  # a scene camera stands outside the room and looks up at the ceiling
        box((LEFT + RIGHT) / 2, (FRONT + BACK) / 2, HEIGHT + .012, RIGHT - LEFT + .5, BACK - FRONT + .5, .02,
            "plaster", 0)


def shell(side="left", centre=0., width=3., low=.98, high=HEIGHT - .24, columns=4):
    """Two plastered walls, floor, trim and one window in the left or back wall.

    Returns the opening, which light.room uses to bring the daylight in.
    """
    opening = (centre, width, low, high)
    floor()
    walls = {"back": (dict(y=BACK), LEFT - THICK, LEFT + .07, RIGHT),
             "left": (dict(x=LEFT, turn=math.pi / 2), FRONT, FRONT, BACK)}
    for name, (where, outer, start, stop) in walls.items():
        with place(**where):
            wall(outer, stop, opening if name == side else None)
            soffit(start, stop)
            if name == side:
                window(*opening, columns)
    moulding((RIGHT, BACK, 0), (LEFT, BACK, 0), SKIRTING, "endgrain", "Skirting")
    moulding((LEFT, BACK - .016, 0), (LEFT, FRONT, 0), SKIRTING, "endgrain", "Skirting")
    if opts.view in "BC" or (perspective and side == "back"):  # a scene camera sees the right wall too
        with place(x=RIGHT, turn=-math.pi / 2):
            wall(-BACK - THICK, -FRONT)  # past the back wall's outer face, so no sun leaks through the corner
        if perspective:
            moulding((RIGHT, FRONT, 0), (RIGHT, BACK - .016, 0), SKIRTING, "endgrain", "Skirting")
    enclosure()
    middle = (low + high) / 2
    if side == "left":
        at, inward, along = Vector((LEFT - THICK, centre, middle)), Vector((1, 0, 0)), Vector((0, 1, 0))
    else:
        at, inward, along = Vector((centre, BACK + THICK, middle)), Vector((0, -1, 0)), Vector((1, 0, 0))
    found = SimpleNamespace(centre=at, inward=inward, along=along, width=width, height=high - low,
                            side=side, frame=(centre, width, low, high, columns), wall=walls[side][0])
    outdoors.build(found)
    stage.opening = found
    return found


def renovation_trim(opening):
    """Timber window frame, casing and a taller panelled skirting over the original trim.

    Build it in its own section after the shell. Every part is a little larger than what it
    replaces, so nothing of the original shows at the edges.
    """
    x, w, z0, z1, columns = opening.frame
    case, proud = .072, .022
    with place(**opening.wall):
        window(x, w, z0, z1, columns, finish="walnut", grow=.0035, glazed=False)
        for sign in (-1, 1):
            box(x + sign * (w / 2 + case / 2 - .004), -proud / 2, (z0 + z1 + case) / 2, case, proud, z1 - z0 + case,
                "walnut", .0025, grain="z")
        box(x, -proud / 2, z1 + case / 2, w + 2 * case - .008, proud, case, "walnut", .0025)
    moulding((RIGHT, BACK, 0), (LEFT, BACK, 0), TALL_SKIRTING, "walnut", "Skirting")
    moulding((LEFT, BACK - .022, 0), (LEFT, FRONT, 0), TALL_SKIRTING, "walnut", "Skirting")
