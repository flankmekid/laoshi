"""Turn a flat drawing on a plain backdrop into a sprite.

    python art/sprite.py DRAWING.png OUT [--stick X Y TILT]

Writes OUT-base.png, a cutout with no added light for the app's shader layers, and OUT-lit.png, a preview with one soft
light from the upper left. `--stick` puts Yue's hair stick and jade bead through the bun centred at X Y. TILT leans the
bead's end: 2.6 is nearly level to the right, -2.6 to the left. Anima misplaces the stick, so leave it out of the prompt.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

FINE = 4
OUTLINE, WOOD, SHINE = (22, 14, 14), (112, 70, 48), (150, 100, 68)
CORD, JADE, JADE_SHADE = (138, 96, 58), (94, 156, 134), (62, 116, 102)
PREVIEW = np.array((222, 229, 231))


def lab(image):
    return cv2.cvtColor(image.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def cut_out(image):
    """The figure's opacity. Gaps inside a bent arm or between strands of hair are see-through."""
    pixels = lab(image)
    backdrop = np.median(pixels[:12, :12].reshape(-1, 3), axis=0)
    light = pixels[..., 0]
    distance = np.linalg.norm(pixels - backdrop, axis=2)
    drawn = ((distance > 5) | (light > backdrop[0] + 4)).astype(np.uint8)
    drawn = cv2.morphologyEx(drawn, cv2.MORPH_CLOSE, np.ones((3, 3)))
    flood = np.pad(1 - drawn, 1, constant_values=1)
    cv2.floodFill(flood, None, (0, 0), 2)
    outside = flood[1:-1, 1:-1] == 2

    red, yellow = pixels[..., 1], pixels[..., 2]
    chroma = np.hypot(red, yellow)
    iris = (chroma > 14) & (light < 62) & (yellow > 3) & ((red > 0.7 * yellow) | (red < -8))
    iris = cv2.morphologyEx(iris.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5)))
    beside_iris = cv2.dilate(iris, np.ones((13, 13))) > 0
    warm = (chroma > 5) & (red > 0) & (yellow > 0)
    skin = ((light > 60) & warm).astype(np.uint8)
    beside_skin = cv2.dilate(cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3, 3))), np.ones((11, 11))) > 0
    pale = (((distance < 3.2) | ((light > backdrop[0] - 1) & (chroma < 4) & (yellow < 1.5))) & ~outside).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(pale, connectivity=4)
    for i in range(1, count):
        gap = labels == i
        area = stats[i, cv2.CC_STAT_AREA]
        small = area < 400
        if area < 8 or small and beside_iris[gap].any():
            continue
        # Glints on glasses, white cloth and thin gaps between strands look alike. A small gap must sit in dark, colourless
        # hair and stay close to the backdrop's colour.
        around = (cv2.dilate(gap.astype(np.uint8), np.ones((9, 9))) > 0) & ~gap
        dark_around = np.median(light[around]) < 40 and np.median(chroma[around]) < 9
        cool = np.median(distance[gap]) < 7.5 and np.median(yellow[gap]) < 0.5
        in_hair = small and dark_around and cool and not beside_skin[gap].any()
        if in_hair or area >= 60 and np.median(distance[gap]) < 3.2:
            outside |= gap
    # Outlines often have a thin halo that is brighter than the backdrop.
    clear = (distance < 4) | ((light > backdrop[0] - 1) & (chroma < 4) & (yellow < 1.5))
    for _ in range(3):
        outside |= (cv2.dilate(outside.astype(np.uint8), np.ones((3, 3))) > 0) & clear

    # Outlines fade into the backdrop. Follow each one inwards while it still gets darker.
    alpha = 1 - outside.astype(np.float32)
    darkest = cv2.erode(light, np.ones((5, 5)))
    faded = np.clip((backdrop[0] - light) / np.maximum(backdrop[0] - darkest, 1), 0, 1)
    reached = outside
    for _ in range(3):
        lightest_allowed = cv2.erode(np.where(reached, light, 999).astype(np.float32), np.ones((3, 3)))
        step = ~reached & (light < lightest_allowed) & (lightest_allowed < 999)
        alpha[step] = faded[step]
        reached = reached | step
    # Pale crumbs in the corners of narrow gaps are not reached that way.
    pale = ((light > 45) & (chroma < 10) & ~reached).astype(np.uint8)
    _, labels, stats, _ = cv2.connectedComponentsWithStats(pale, connectivity=8)
    crumbs = np.isin(labels, np.flatnonzero(stats[:, cv2.CC_STAT_AREA] < 16))
    crumbs &= cv2.dilate(outside.astype(np.uint8), np.ones((7, 7))) > 0
    alpha[crumbs] = faded[crumbs]
    # Where the outline has a break, the cut runs through it and bites into skin or white cloth.
    solid = cv2.copyMakeBorder((alpha > 0.5).astype(np.uint8), 0, 20, 0, 0, cv2.BORDER_REPLICATE)
    closed = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))[:-20]
    cloth_or_skin = (light > backdrop[0] + 3) | ((light > 80) & warm)
    # Grow it back from the solid part, so the bright halo on the far side of an outline stays out.
    regrown = cv2.morphologyEx(((alpha > 0.9) & cloth_or_skin).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
    allowed = ((closed > 0) & cloth_or_skin).astype(np.uint8)
    for _ in range(10):
        regrown |= cv2.dilate(regrown, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))) & allowed
    alpha[regrown > 0] = 1
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0.05).astype(np.uint8), connectivity=8)
    return alpha * (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]))


def without_backdrop(image, alpha):
    backdrop = np.median(image[:12, :12].reshape(-1, 3), axis=0)
    edge = (alpha > 0.02) & (alpha < 0.98)
    weight = alpha[edge][:, None]
    image = image.copy()
    image[edge] = ((image[edge] - backdrop * (1 - weight)) / weight).clip(0, 255)
    return image


def add_stick(image, alpha, x, y, tilt):
    """Drawn behind the hair, so only the ends that clear the bun show."""
    height, width = alpha.shape
    colour = np.zeros((height * FINE, width * FINE, 3), np.float32)
    shape = np.zeros((height * FINE, width * FINE), np.uint8)
    lean = 0.34 * tilt
    along = np.array([lean, -np.sqrt(1 - lean ** 2)])
    across = np.array([-along[1], along[0]])

    def at(distance, side):
        return tuple(int(v * FINE) for v in np.array([x, y]) + along * distance + across * side)

    def bar(start, end, thin, thick):
        return np.array([at(start, -thin), at(end, -thick), at(end, thick), at(start, thin)])

    cv2.fillPoly(shape, [bar(-78, 84, 3.4, 5)], 255)
    cv2.circle(shape, at(84, 0), 5 * FINE, 255, -1)
    cv2.fillPoly(colour, [bar(-90, 100, 9, 9)], OUTLINE)
    cv2.fillPoly(colour, [bar(-76, 83, 1.9, 3.5)], WOOD)
    cv2.circle(colour, at(83, 0), round(3.5 * FINE), WOOD, -1)
    cv2.fillPoly(colour, [np.array([at(-74, -1.5), at(82, -3), at(82, -0.6), at(-74, -0.3)])], SHINE)
    cv2.line(colour, at(73, -4), at(73, 4), OUTLINE, FINE)
    shape = cv2.resize(shape, (width, height), interpolation=cv2.INTER_AREA) / 255
    colour = cv2.resize(colour, (width, height), interpolation=cv2.INTER_AREA)
    shown = (shape * (1 - alpha))[..., None]
    image = image * (1 - shown) + colour * shown
    return add_bead(image, np.maximum(alpha, shape), *(np.array([x, y]) + along * 78))


def add_bead(image, alpha, x, y):
    """Yue's jade bead and tassel, hanging straight down from a point on the hair stick."""
    height, width = alpha.shape
    colour = np.full((height * FINE, width * FINE, 3), OUTLINE, np.float32)
    shape = np.zeros((height * FINE, width * FINE), np.uint8)

    def at(across, down):
        return tuple(int(v * FINE) for v in (x + across, y + down))

    def tassel(grow):
        return np.array([at(-1.2 - grow, 36), at(1.2 + grow, 36), at(3 + grow, 53 + grow), at(-3 - grow, 53 + grow)])

    for layer, value, grow in ((shape, 255, 1.4), (colour, CORD, 0)):
        cv2.line(layer, at(0, -4), at(0, 40), value, round((1.6 + 2 * grow) * FINE))
        cv2.fillPoly(layer, [tassel(grow)], value)
    cv2.circle(shape, at(0, 28), round(9.4 * FINE), 255, -1)
    cv2.circle(colour, at(0, 28), round(9.4 * FINE), OUTLINE, -1)
    cv2.circle(colour, at(0, 28), 8 * FINE, JADE_SHADE, -1)
    cv2.circle(colour, at(-1.6, 26.4), round(5.8 * FINE), JADE, -1)
    shape = cv2.resize(shape, (width, height), interpolation=cv2.INTER_AREA) / 255
    colour = cv2.resize(colour, (width, height), interpolation=cv2.INTER_AREA)
    return image * (1 - shape[..., None]) + colour * shape[..., None], np.maximum(alpha, shape)


def light(image, alpha):
    solid = np.pad((alpha > 0.5).astype(np.uint8), 90)
    solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (71, 71)))
    solid = cv2.GaussianBlur(solid[90:-90, 90:-90].astype(np.float32), (0, 0), 1.5)

    def moved(x, y, blur):
        shifted = cv2.warpAffine(solid, np.float32([[1, 0, x], [0, 1, y]]), solid.shape[::-1], borderMode=cv2.BORDER_REPLICATE)
        return cv2.GaussianBlur(shifted, (0, 0), blur)

    shade = np.clip(solid - moved(-46, -8, 16), 0, 1)
    rim = np.clip(solid - moved(12, 10, 5), 0, 1) * (1 - shade)
    bright, red, yellow = cv2.split(lab(image))
    # Cream and khaki cloth are nearly as warm as skin but less red.
    skin = ((bright > 70) & (np.hypot(red, yellow) > 5) & (red > 1.7) & (yellow > 0) & (yellow < 34)).astype(np.float32)
    skin = cv2.GaussianBlur(skin, (0, 0), 1)[..., None]
    tint = np.array([0.70, 0.68, 0.78]) * (1 - skin) + np.array([0.93, 0.84, 0.82]) * skin
    low = np.clip((np.linspace(0, 1, alpha.shape[0]) - 0.45) / 0.55, 0, 1)[:, None, None]
    image = image * (1 - shade[..., None] * (1 - tint)) * (1 - 0.10 * low)
    return image + (255 - image) * 0.09 * rim[..., None] * (1 - skin) * np.array([1, 0.98, 0.92])


def save(image, path):
    Image.fromarray(image.clip(0, 255).astype(np.uint8)).save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("drawing", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--stick", nargs=3, type=float, metavar=("X", "Y", "TILT"))
    args = parser.parse_args()
    image = np.array(Image.open(args.drawing).convert("RGB")).astype(np.float32)
    alpha = cut_out(image)
    image = without_backdrop(image, alpha)
    if args.stick:
        image, alpha = add_stick(image, alpha, *args.stick)
    save(np.dstack([image, alpha * 255]), f"{args.out}-base.png")
    save(light(image, alpha) * alpha[..., None] + PREVIEW * (1 - alpha[..., None]), f"{args.out}-lit.png")
