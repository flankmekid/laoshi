"""The studio key from a01, lying flat: brass key, steel ring through its bow, blank card tag."""


def loop(r, cx, cy, n=48):
    return [(cx + r * math.cos(a), cy + r * math.sin(a), 0) for a in (i * math.tau / n for i in range(n + 1))]


def studio_key():
    section("item")
    t = .0024
    with place(0, 0, t / 2):
        sweep(loop(.0135, 0, .062), .0075, t, "brass", square=4, sides=16, caps=False, name="Bow")
        b = Builder()
        b.prism([(-.012, .046), (-.017, .038), (-.009, .03), (.009, .03), (.017, .038), (.012, .046)], -t / 2, t / 2,
                "brass")
        b.prism([(-.0055, .03), (-.0055, -.052), (0, -.058), (.0055, -.054), (.0055, -.046), (.0095, -.042),
                 (.0055, -.036), (.0095, -.03), (.0055, -.024), (.0095, -.018), (.0055, -.012), (.0055, .03)][::-1],
                -t / 2, t / 2, "brass")
        b.build("Key", bevel=.0004)
        box(0, -.01, t / 2 + .0001, .0016, .07, .0004, ("#8a6d3b", "cover"), 0)  # the milled groove
    sweep(loop(.019, 0, .09, 64), .0024, .0024, "steel", square=2, sides=10, caps=False, name="Ring")
    tag = Builder()
    tag.prism([(.012, .1), (.07, .118), (.062, .148), (.004, .13)], 0, .0008, ("#e6dccb", "paper"))
    tag.build("Tag", bevel=.0002)
    sweep(curve([(.016, .106, .0012), (.012, .108, .002), (.006, .104, .0028)], 8), .0011, .0011,
          ("#8c5e4d", "cover"), square=2, sides=6, name="String")


builders["key"] = studio_key
