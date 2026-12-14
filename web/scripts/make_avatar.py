"""Generate the placeholder laoshi avatar parts (PLAN 7.2).

The layers are full-canvas 1024x1536 transparent PNGs aligned to the anchors in
manifest.json. The owner can replace any file with real art that keeps the same
name, canvas and alignment; the app reads the manifest, so no code changes.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "static" / "avatar"
ICONS = Path(__file__).resolve().parents[1] / "static" / "icons"
W, H = 1024, 1536
S = 2

PAPER = "#f3eadb"
CARD = "#fbf5ea"
HAIR = "#2c2620"
HAIR_HI = "#44382d"
SKIN = "#f0c7a2"
SKIN_SHADE = "#dda57c"
BLUSH = (230, 151, 128, 120)
INK = "#2a211c"
CARDIGAN = "#b23a26"
CARDIGAN_DARK = "#8b2c1c"
SHIRT = "#f8efe0"
LIP = "#8e3b30"
MOUTH = "#642620"
TEETH = "#fff7ea"
FRAME = "#2a211c"


def B(x0, y0, x1, y1):
    return tuple(int(round(v * S)) for v in (x0, y0, x1, y1))


def layer():
    return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))


def ellipse(draw, xy, fill=None, outline=None, width=0):
    draw.ellipse(B(*xy), fill=fill, outline=outline, width=int(round(width * S)))


def rrect(draw, xy, radius, fill=None, outline=None, width=0):
    draw.rounded_rectangle(
        B(*xy), radius=int(radius * S), fill=fill, outline=outline, width=int(round(width * S))
    )


def poly(draw, points, fill=None, outline=None):
    draw.polygon([(int(x * S), int(y * S)) for x, y in points], fill=fill, outline=outline)


def stroke(draw, points, fill, width):
    pts = [(int(x * S), int(y * S)) for x, y in points]
    draw.line(pts, fill=fill, width=int(round(width * S)), joint="curve")
    radius = width * S / 2
    for x, y in pts:
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def arc(draw, xy, start, end, fill, width):
    draw.arc(B(*xy), start, end, fill=fill, width=int(round(width * S)))


def save(image, name):
    image.resize((W, H), Image.Resampling.LANCZOS).save(OUT / name, optimize=True)


def hair_back():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (232, 262, 792, 950), fill=HAIR)
    rrect(d, (250, 480, 774, 1010), 235, fill=HAIR)
    ellipse(d, (280, 300, 490, 520), fill=HAIR_HI)
    save(image, "hair_back.png")


def body():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (118, 892, 906, 1330), fill=CARDIGAN)
    rrect(d, (118, 1040, 906, 1800), 180, fill=CARDIGAN)
    # shirt V and collar
    poly(d, [(438, 880), (586, 880), (512, 1026)], fill=SHIRT)
    poly(d, [(386, 892), (452, 900), (512, 1018), (418, 1018)], fill=SHIRT)
    poly(d, [(638, 892), (572, 900), (512, 1018), (606, 1018)], fill=SHIRT)
    stroke(d, [(400, 892), (512, 1032), (624, 892)], CARDIGAN_DARK, 5)
    # cardigan seam and buttons
    stroke(d, [(512, 1080), (512, 1536)], CARDIGAN_DARK, 4)
    for y in (1130, 1230, 1330):
        ellipse(d, (500, y - 12, 524, y + 12), fill="#e7c892")
        ellipse(d, (506, y - 6, 518, y + 6), fill=CARDIGAN_DARK)
    # shoulder highlights
    arc(d, (170, 950, 450, 1220), 195, 265, "#c94b34", 10)
    arc(d, (574, 950, 854, 1220), 275, 345, "#c94b34", 10)
    save(image, "body.png")


def neck():
    image = layer()
    d = ImageDraw.Draw(image)
    rrect(d, (442, 742, 582, 945), 62, fill=SKIN)
    ellipse(d, (452, 760, 572, 830), fill=SKIN_SHADE)
    save(image, "neck.png")


def face_base():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (250, 548, 330, 710), fill=SKIN)
    ellipse(d, (694, 548, 774, 710), fill=SKIN)
    ellipse(d, (292, 330, 732, 846), fill=SKIN)
    # soft blush
    blush = layer()
    b = ImageDraw.Draw(blush)
    ellipse(b, (332, 640, 438, 692), fill=BLUSH)
    ellipse(b, (586, 640, 692, 692), fill=BLUSH)
    blush = blush.filter(ImageFilter.GaussianBlur(radius=16 * S))
    image = Image.alpha_composite(image, blush)
    d = ImageDraw.Draw(image)
    # nose
    arc(d, (498, 650, 526, 684), 20, 160, SKIN_SHADE, 5)
    save(image, "face_base.png")


def eyes_open():
    image = layer()
    d = ImageDraw.Draw(image)
    for cx in (418, 606):
        ellipse(d, (cx - 31, 566, cx + 31, 620), fill=INK)
        ellipse(d, (cx - 20, 560, cx + 2, 578), fill="#fffdf8")
        ellipse(d, (cx + 10, 598, cx + 22, 610), fill="#fffdf8")
        arc(d, (cx - 36, 554, cx + 36, 630), 195, 345, HAIR, 6)
    save(image, "eyes_open.png")


def eyes_half():
    image = layer()
    d = ImageDraw.Draw(image)
    for cx in (418, 606):
        d.pieslice(B(cx - 30, 568, cx + 30, 620), start=0, end=180, fill=INK)
        ellipse(d, (cx - 17, 587, cx + 1, 603), fill="#fffdf8")
        stroke(d, [(cx - 36, 584), (cx + 36, 584)], HAIR, 7)
    save(image, "eyes_half.png")


def eyes_closed():
    image = layer()
    d = ImageDraw.Draw(image)
    for cx in (418, 606):
        arc(d, (cx - 32, 560, cx + 32, 614), 200, 340, INK, 8)
        stroke(d, [(cx - 30, 586), (cx - 40, 594)], INK, 5)
        stroke(d, [(cx + 30, 586), (cx + 40, 594)], INK, 5)
    save(image, "eyes_closed.png")


def brows_neutral():
    image = layer()
    d = ImageDraw.Draw(image)
    arc(d, (378, 512, 462, 570), 205, 335, HAIR, 11)
    arc(d, (562, 512, 646, 570), 205, 335, HAIR, 11)
    save(image, "brows_neutral.png")


def brows_raised():
    image = layer()
    d = ImageDraw.Draw(image)
    arc(d, (375, 486, 463, 552), 202, 338, HAIR, 12)
    arc(d, (561, 486, 649, 552), 202, 338, HAIR, 12)
    save(image, "brows_raised.png")


def brows_down():
    image = layer()
    d = ImageDraw.Draw(image)
    stroke(d, [(382, 540), (458, 556)], HAIR, 11)
    stroke(d, [(642, 540), (566, 556)], HAIR, 11)
    save(image, "brows_down.png")


def mouth_closed():
    image = layer()
    d = ImageDraw.Draw(image)
    arc(d, (486, 676, 538, 722), 35, 145, LIP, 7)
    save(image, "mouth_closed.png")


def mouth_smile():
    image = layer()
    d = ImageDraw.Draw(image)
    d.chord(B(462, 668, 562, 736), start=10, end=170, fill=MOUTH, outline=LIP, width=int(5 * S))
    d.chord(B(480, 704, 544, 732), start=10, end=170, fill="#d66a5c")
    save(image, "mouth_smile.png")


def mouth_a():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (480, 672, 544, 736), fill=MOUTH, outline=LIP, width=5)
    ellipse(d, (496, 710, 528, 730), fill="#d66a5c")
    save(image, "mouth_a.png")


def mouth_ie():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (466, 682, 558, 730), fill=MOUTH, outline=LIP, width=5)
    rrect(d, (478, 688, 546, 706), 8, fill=TEETH)
    save(image, "mouth_ie.png")


def mouth_ou():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (488, 670, 536, 730), fill=MOUTH, outline=LIP, width=5)
    ellipse(d, (502, 708, 522, 724), fill="#d66a5c")
    save(image, "mouth_ou.png")


def hair_front():
    image = layer()
    d = ImageDraw.Draw(image)
    ellipse(d, (280, 286, 744, 566), fill=HAIR)
    ellipse(d, (250, 430, 354, 838), fill=HAIR)
    ellipse(d, (670, 430, 774, 838), fill=HAIR)
    # side-swept fringe highlight
    arc(d, (334, 330, 590, 560), 200, 310, HAIR_HI, 10)
    stroke(d, [(560, 300), (640, 462)], HAIR_HI, 12)
    save(image, "hair_front.png")


def accessory_glasses():
    image = layer()
    d = ImageDraw.Draw(image)
    for cx in (418, 606):
        ellipse(d, (cx - 80, 512, cx + 80, 672), fill=(255, 252, 246, 24))
        ellipse(d, (cx - 80, 512, cx + 80, 672), outline=FRAME, width=9)
    stroke(d, [(498, 580), (526, 580)], FRAME, 8)
    stroke(d, [(338, 574), (286, 556)], FRAME, 8)
    stroke(d, [(686, 574), (738, 556)], FRAME, 8)
    save(image, "accessory_glasses.png")


def compose(expression="smile"):
    names = [
        "hair_back.png", "body.png", "neck.png", "face_base.png",
        "eyes_open.png", "brows_neutral.png", f"mouth_{expression}.png",
        "hair_front.png",
    ]
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for name in names:
        image = Image.alpha_composite(image, Image.open(OUT / name).convert("RGBA"))
    return image


def make_preview():
    avatar = compose("smile")
    preview = Image.new("RGB", (W, H), PAPER)
    preview.paste(avatar, (0, 0), avatar)
    preview.resize((512, 768), Image.Resampling.LANCZOS).save(OUT / "preview.png")
    avatar.resize((512, 768), Image.Resampling.LANCZOS).save(OUT / "fallback.png", optimize=True)


def make_icons():
    ICONS.mkdir(parents=True, exist_ok=True)
    avatar = compose("smile")
    # crop the head, then place it on a warm seal-like roundel
    head = avatar.crop((248, 252, 776, 928))
    size = 512
    icon = Image.new("RGB", (size, size), PAPER)
    d = ImageDraw.Draw(icon)
    d.ellipse((26, 26, size - 26, size - 26), fill=CARD, outline=CARDIGAN, width=10)
    scale = 0.82
    head.thumbnail((int(528 * scale), int(676 * scale)), Image.Resampling.LANCZOS)
    icon.paste(head, ((size - head.width) // 2, 34), head)
    icon.save(ICONS / "icon-512.png", optimize=True)
    icon.resize((192, 192), Image.Resampling.LANCZOS).save(ICONS / "icon-192.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hair_back()
    body()
    neck()
    face_base()
    eyes_open()
    eyes_half()
    eyes_closed()
    brows_neutral()
    brows_raised()
    brows_down()
    mouth_closed()
    mouth_smile()
    mouth_a()
    mouth_ie()
    mouth_ou()
    hair_front()
    accessory_glasses()
    make_preview()
    make_icons()
    print("avatar parts written to", OUT)


if __name__ == "__main__":
    main()
