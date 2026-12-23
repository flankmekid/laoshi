"""Lay real playing cards over the ones a picture model garbled.

    python art/cards.py PICTURE.png OUT.png "A♦:1045,57 1147,27 1183,185 1073,214" ...

Each card is its face, then its top left, top right, bottom right and bottom left corners in the picture.
Later cards lie on top. Each card takes its light from the picture underneath it.
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 500, 700
INK = {"♦": (176, 30, 38), "♥": (176, 30, 38), "♠": (28, 26, 32), "♣": (28, 26, 32)}
L, C, R = 150, 250, 350
ROWS = {"A": [(C, 350)], "2": [(C, 130), (C, 570)], "3": [(C, 130), (C, 350), (C, 570)]}
ROWS["4"] = [(x, y) for x in (L, R) for y in (130, 570)]
ROWS["5"] = ROWS["4"] + [(C, 350)]
ROWS["6"] = ROWS["4"] + [(L, 350), (R, 350)]
ROWS["7"] = ROWS["6"] + [(C, 240)]
ROWS["8"] = ROWS["7"] + [(C, 460)]
ROWS["9"] = [(x, y) for x in (L, R) for y in (130, 277, 423, 570)] + [(C, 350)]
ROWS["10"] = ROWS["9"][:-1] + [(C, 203), (C, 497)]


def face(rank, suit):
    card = Image.new("RGB", (W, H), "white")
    corner = Image.new("RGB", (90, 150), "white")
    draw = ImageDraw.Draw(corner)
    draw.text((45, 45), rank, INK[suit], ImageFont.truetype("georgiab.ttf", 74 if rank != "10" else 56), anchor="mm")
    draw.text((45, 112), suit, INK[suit], ImageFont.truetype("seguisym.ttf", 66), anchor="mm")
    size = 260 if rank == "A" else 128
    for x, y in ROWS[rank]:
        pip = Image.new("RGB", (size, size), "white")
        ImageDraw.Draw(pip).text((size // 2, size // 2), suit, INK[suit], ImageFont.truetype("seguisym.ttf", size), anchor="mm")
        mask = pip.convert("L").point(lambda v: 255 - v)
        card.paste(pip.rotate(180) if y > 350 else pip, (x - size // 2, y - size // 2), mask.rotate(180) if y > 350 else mask)
    card.paste(corner, (8, 12))
    card.paste(corner.rotate(180), (W - 98, H - 162))
    return np.array(card)


def lay(picture, original, name, corners):
    shape = Image.new("L", (W, H))
    ImageDraw.Draw(shape).rounded_rectangle((0, 0, W - 1, H - 1), 34, fill=255)
    # Warp at four times the size and shrink, or the edges come out jagged.
    warp = cv2.getPerspectiveTransform(np.float32([(0, 0), (W, 0), (W, H), (0, H)]), np.float32(corners) * 4)
    size = (picture.shape[1], picture.shape[0])
    card, mask = (
        cv2.resize(cv2.warpPerspective(image, warp, (size[0] * 4, size[1] * 4)), size, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        for image in (face(name[:-1], name[-1]), np.array(shape))
    )
    paper = cv2.GaussianBlur(cv2.dilate(original, np.ones((31, 31))), (0, 0), 14)
    shadow = cv2.GaussianBlur(np.roll(mask, (5, 3), (0, 1)), (0, 0), 4)[..., None] * 0.55
    edge = (mask - cv2.erode(mask, np.ones((3, 3))))[..., None] * 0.5
    lit = card * paper * (1 - edge)
    return picture * (1 - shadow) * (1 - mask[..., None]) + lit * mask[..., None]


if __name__ == "__main__":
    source, out, *cards = sys.argv[1:]
    original = np.array(Image.open(source).convert("RGB"), np.float32)
    picture = original
    for card in cards:
        name, corners = card.split(":")
        picture = lay(picture, original, name, [tuple(map(float, c.split(","))) for c in corners.split()])
    Image.fromarray(picture.clip(0, 255).astype(np.uint8)).save(out)
