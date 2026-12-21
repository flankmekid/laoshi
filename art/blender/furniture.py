"""Joined timber and upholstered pieces. Each builds around its own floor-centre origin."""
import math

from mathutils import Vector

from geo import box, curve, cushion, drape, lathe, rng, sweep


def boards(x0, x1, y, z, depth, thick, finish, count, seed, edge=.0016):
    """A glued-up panel running along x. Each stave has its own width and tone."""
    r = rng("boards", seed)
    cuts = [0.] + sorted((i + r.uniform(-.18, .18)) / count for i in range(1, count)) + [1.]
    for a, b in zip(cuts, cuts[1:]):
        box((x0 + x1) / 2, y - depth / 2 + depth * (a + b) / 2, z, x1 - x0, depth * (b - a) - .0005, thick,
            finish, edge)


def drawer_front(x, y, z, w, h):
    """Sits in its opening with an even shadow gap and a routed finger pull."""
    box(x, y, z, w, .02, h, "walnut", .0015)
    box(x, y - .0045, z + h / 2 - .008, .13, .012, .014, "endgrain", .002)


def writing_desk(width=2.44, depth=.8, height=.8, drawers=3, panels=True):
    """Desk with drawers on the sitter's side, which faces -y. Closed ends or open legs."""
    top, inset, post, apron = .036, .055, .058, .135
    under = height - top
    boards(-width / 2, width / 2, 0, height - top / 2, depth, top, "walnut", 6, "desk")
    front, rear = -depth / 2 + .045, depth / 2 - .045
    for sign in (-1, 1):
        x = sign * (width / 2 - inset)
        for y in (front, rear):
            box(x, y, under / 2, post, post, under, "walnut", .003)
        between = rear - front - post
        if not panels:
            box(x, (front + rear) / 2, under - apron / 2, .022, between, apron, "walnut", .002)
            continue
        box(x, (front + rear) / 2, under / 2 + .035, .022, between, under - .07, "walnut", .001, grain="z")
        box(x, (front + rear) / 2, .07, .034, between, .07, "walnut")
    span = width - 2 * inset - post
    z, face = under - apron / 2, front + .012
    for rail in (under - .008, under - apron + .008):
        box(0, face, rail, span, .024, .016, "walnut")
    gap = span / drawers
    for i in range(drawers + 1):
        x = -span / 2 + i * gap
        box(min(max(x, -span / 2 + .009), span / 2 - .009), face, z, .018, .024, apron - .032, "walnut")
    for i in range(drawers):
        drawer_front(-span / 2 + (i + .5) * gap, face, z, gap - .023, apron - .037)
    box(0, front + .2, z, span, .36, apron - .04, "endgrain", .001)
    skirt = .4 if panels else apron
    box(0, rear - .01, under - skirt / 2, span, .018, skirt, "walnut", .001)


def side_chair(upholstery="navy"):
    """Steam-bent posts, curved crest and splats, stuffed seat. The sitter faces +y."""
    seat, w = .445, .43
    for sign in (-1, 1):
        x = sign * (w / 2 - .018)
        leg = curve([(x * 1.02, .205, 0), (x, .195, .2), (x, .19, seat - .012)], 14)
        sweep(leg, [.026, .036], [.026, .038], "walnut", up=(0, 1, 0))
        box(x, 0, seat - .04, .022, .35, .056, "walnut", .003)
        box(x, -.008, .19, .016, .39, .026, "walnut", .004)
    for y in (.196, -.183):
        box(0, y, seat - .04, w - .06, .022, .056, "walnut", .003)
    box(0, -.01, .19, w - .05, .018, .024, "walnut", .004)
    lean = curve([(-.185, .44), (-.222, .66), (-.30, .872)], 40)

    def back(u, z):
        """A point on the shallow curve between the posts."""
        y = min(lean, key=lambda p: abs(p.y - z)).x
        return Vector((u, y - .026 * (1 - (2 * u / w) ** 2), z))
    # Legs, back posts and crest are one bent run, so the shoulders turn without a joint.
    x = w / 2 - .018
    rise = [(x * 1.02, -.245, 0), (x, -.2, .22), (x, -.185, .44), (x, -.222, .66), (x * .985, -.268, .79),
            (x * .87, -.296, .858), (x * .5, -.319, .873)]
    bow = [*((-px, py, pz) for px, py, pz in rise), (0, -.325, .876), *reversed(rise)]
    sweep(curve(bow, 130), [.03, .034, .034, .034, .05, .08, .084, .08, .05, .034, .034, .034, .03],
          [.038, .046, .048, .042, .034, .027, .026, .027, .034, .042, .048, .046, .038], "walnut", up=(0, 1, 0),
          square=3.6, sides=28, name="Bent back")
    for x, wide in ((-.108, .05), (0, .066), (.108, .05)):
        splat = curve([Vector((x, -.186, .43)), *(back(x, z) for z in (.54, .66, .76, .83))], 24)
        sweep(splat, .011, wide, "walnut", up=(1, 0, 0), square=6)
    cushion(w - .012, .425, .075, upholstery, (0, .01, seat + .001), seed="chair", plump=.3, pinch=.015,
            flat_base=True, piping=.007, crease=.0022)


def stool(upholstery="rust"):
    """Low upholstered stool with splayed legs and rails."""
    for a in range(4):
        angle = math.pi / 4 + a * math.pi / 2
        c, s = math.cos(angle), math.sin(angle)
        sweep([(c * .225, s * .225, 0), (c * .185, s * .185, .39)], [.022, .034], [.022, .034], "walnut",
              up=(-s, c, 0), square=3)
        sweep([(c * .205, s * .205, .17), (-s * .205, c * .205, .17)], .016, .022, "walnut", square=3, sides=12)
    lathe([(0, .375), (.2, .375), (.212, .381), (.212, .408), (.206, .414), (0, .414)], "walnut", name="Seat ring")
    profile = [(0, .412), (.2, .412), (.214, .42), (.218, .434), (.211, .449), (.19, .461), (.14, .47),
               (.07, .475), (.02, .4745), (.008, .472), (0, .472)]
    lathe(profile, upholstery, name="Stool cushion", wobble=.012)
    ring = [(.2185 * math.cos(i * math.tau / 60), .2185 * math.sin(i * math.tau / 60), .4345) for i in range(62)]
    sweep(ring, .006, .006, upholstery, square=2, sides=8, caps=False)


def bookcase(width=1.7, depth=.34, height=1.08, shelves=2, plinth=.1):
    """Open case. Returns the inner width and each bay as (z, clear height)."""
    side, shelf, top = .028, .026, .032
    boards(-width / 2 - .022, width / 2 + .022, -.006, height - top / 2, depth + .036, top, "walnut", 3, width)
    for sign in (-1, 1):
        box(sign * (width / 2 - side / 2), 0, (height - top) / 2, side, depth, height - top, "walnut", .002)
    inner = width - 2 * side
    box(0, depth / 2 - .012, (height + plinth) / 2 - .02, inner, .008, height - plinth - .04, "endgrain", 0, grain="z")
    box(0, -depth / 2 + .03, plinth / 2, inner, .018, plinth - .004, "walnut")
    clear = (height - top - plinth) / shelves
    bays = []
    for i in range(shelves):
        z = plinth + i * clear
        box(0, -.006, z + shelf / 2, inner - .001, depth - .02, shelf, "walnut", .002)
        bays.append((z + shelf, clear - shelf))
    return inner, bays


def single_bed(duvet="sage", width=1.06, length=2.04):
    """Framed bed with a mattress, a fallen duvet and a plumped pillow. The headboard is at +y."""
    head, foot, rail = length / 2, -length / 2, .27
    half = width / 2
    frame = [box(0, foot + .025, rail, width - .112, .03, .13, "walnut", .003)]
    for sign in (-1, 1):
        x = sign * (half - .028)
        box(x, head - .025, .45, .056, .05, .9, "walnut", .004)
        frame += [box(x, foot + .025, .18, .056, .05, .36, "walnut", .004),
                  box(x, 0, rail, .03, length - .1, .13, "walnut", .003)]
    crest = [(-half + .02, head - .025, .9), (0, head - .025, .935), (half - .02, head - .025, .9)]
    sweep(curve(crest, 24), [.044, .05, .044], [.06, .075, .06], "walnut", square=4)
    box(0, head - .025, .5, width - .112, .03, .08, "walnut", .003)
    for i in range(9):
        box((i - 4) * (width - .16) / 9, head - .025, .715, .05, .014, .37, "walnut", .002)
    box(0, 0, rail + .03, width - .07, length - .1, .02, "endgrain", .001)

    deep, top = .19, .53
    mattress = cushion(width - .07, length - .11, deep * 2, "linen", (0, -.01, top - deep), seed="mattress",
                       plump=.13, pinch=0, crease=.0025, piping=.008)
    # The duvet starts flat with its top edge turned back, then drops over the mattress.
    r = rng("duvet")
    lift, across = top + .05, 64
    path = [(foot - .13 + .0265 * i, lift) for i in range(56)]
    turn = path[-1][0]
    path += [(turn + .022 * math.sin(a), lift + .022 * (1 - math.cos(a))) for a in (.6, 1.2, 1.9, 2.5)]
    path += [(turn - .0265 * i, lift + .044) for i in range(1, 11)]
    phase = [r.uniform(0, 6) for _ in range(6)]

    def ripple(x, y):
        return .012 * (math.sin(7 * x + 4 * y + phase[0]) + math.sin(-5 * x + 9 * y + phase[1])
                       + .6 * math.sin(16 * x + 3 * y + phase[2]))
    spread = width + .4
    rows = [[((k / across - .5) * spread + .02 * math.sin(3 * y + phase[3]) + .03, y + .018 * math.sin(5 * k / across + phase[4]),
              z + ripple((k / across - .5) * spread, y) + .03) for k in range(across + 1)] for y, z in path]
    drape(rows, [mattress, *frame], duvet, thick=.034, name="Duvet")
    cushion(.66, .42, .17, "linen", (.0, head - .31, top + .075), seed="pillow", crease=.009, plump=.45,
            pinch=.05, piping=.004, rot=(.34, .02, .05))
