"""Cut the generated art in art-inbox/ into the app's transparent pictures.

    python web/scripts/cut-art.py rain
    python web/scripts/cut-art.py desk
    python web/scripts/cut-art.py frame

A look is read from art-inbox/<look>/all.png, sheet-1.png to sheet-3.png, or single <pose>.png
pictures, all on magenta. Each head is moved onto the original's, so the existing blinks and
mouths fit. Needs opencv-python, numpy and Pillow.
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
YUE = ROOT / "web/static/yue/v1"
SIZE = (768, 1024)
# Left to right, top to bottom. The same order as art-inbox/reference/.
SHEETS = [
    ["welcome", "listen", "explain", "think"],
    ["concern", "laugh", "proud", "read"],
    ["surprise", "tease", "wry", "book"],
]
# all.png has every pose, four to a row. Its cells are narrower than a pose's canvas.
CELL = (615, 1024)
NO_GLASSES = {"festival", "hanfu"}
# Poses whose fringe hides the edge of the blink. They keep the face they were drawn with.
STILL = {"rain": ["concern"], "festival": ["concern"]}
FRAMES = ["clouds", "bamboo", "koi", "plum", "lattice", "moon"]
# How much of a frame's picture its round opening takes up. ProfileFace.svelte relies on it.
OPENING = 0.58
MAGENTA = (255, 0, 255)
# New hair over the forehead costs a good face some of its score.
MATCH = 0.78
# think, laugh, surprise and wry never blink or speak, so they only need to be close.
STILL_FACE = (300, 170, 540, 340)


def face_box(face: dict | None) -> tuple[int, int, int, int]:
    if face is None:
        return STILL_FACE
    (ex, ey), (mx, my) = face["eyes"]["at"], face["mouth"]["at"]
    _, _, ew, eh = face["eyes"]["closed"]
    _, _, mw, mh = face["mouth"]["rest"]
    return min(ex, mx), ey, max(ex + ew, mx + mw), max(ey + eh, my + mh)


def on_magenta(path: Path) -> np.ndarray:
    picture = Image.open(path).convert("RGBA")
    flat = Image.new("RGBA", picture.size, MAGENTA)
    flat.alpha_composite(picture)
    return np.asarray(flat.convert("RGB"))


def cell_left(original: Path) -> int:
    """Where a narrow cell starts on the pose's canvas, so that the figure is centred in it."""
    alpha = np.asarray(Image.open(original).convert("RGBA"))[..., 3]
    _, _, stats, _ = cv2.connectedComponentsWithStats((alpha > 60).astype(np.uint8))
    x, _, width, _, _ = stats[1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))]
    return int(np.clip(x + width // 2 - CELL[0] // 2, 0, SIZE[0] - CELL[0]))


def align(
    picture: np.ndarray, original: np.ndarray, box: tuple[int, int, int, int]
) -> tuple[np.ndarray, float, str]:
    """Scale and move the picture until the face in the box sits where the original's does."""
    left, top, right, bottom = box
    target = cv2.cvtColor(original, cv2.COLOR_RGB2GRAY)[top:bottom, left:right]
    grey = cv2.cvtColor(picture, cv2.COLOR_RGB2GRAY)
    best = (-1.0, 1.0, left, top)
    for scale in np.arange(0.85, 1.1501, 0.005):
        sized = cv2.resize(grey, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(sized, target, cv2.TM_CCOEFF_NORMED))
        best = max(best, (score, scale, x, y))
    score, scale, x, y = best
    dx, dy = left - x, top - y
    # The last rows blend into the sheet's next row, and would be stretched if she moves up.
    picture = picture.copy()
    picture[-8:] = picture[-9]
    moved = cv2.warpAffine(
        picture, np.float32([[scale, 0, dx], [0, scale, dy]]), SIZE,
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE,
    )
    return moved, score, f"match {score:.2f}, moved {dx:+d},{dy:+d}, scale {scale:.3f}"


def cut_out(picture: np.ndarray, pieces: bool = False) -> Image.Image:
    """Remove the magenta. Only the largest shape stays, unless the art is in `pieces`."""
    rgb = picture.astype(np.float32)
    pink = np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]
    screen = np.median(rgb[pink > 200], axis=0)
    strength = min(screen[0], screen[2]) - screen[1]
    alpha = 1 - np.clip((pink / strength - 0.06) / 0.86, 0, 1)
    # Only the outline can be see-through. Purples inside the figure stay solid.
    near_screen = cv2.dilate((alpha < 0.6).astype(np.uint8), np.ones((7, 7), np.uint8))
    alpha[near_screen == 0] = 1
    _, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0.1).astype(np.uint8))
    areas = stats[:, cv2.CC_STAT_AREA].copy()
    areas[0] = 0
    figure = np.isin(labels, np.flatnonzero(areas >= areas.max() * (0.02 if pieces else 1)))
    alpha[~figure] = 0
    solid = np.maximum(alpha, 0.1)[..., None]
    colour = np.clip((rgb - (1 - solid) * screen) / solid, 0, 255)
    # Pink bleeds a few pixels in. The edge may not be redder or bluer than the body behind it.
    edge = cv2.dilate(near_screen, np.ones((9, 9), np.uint8)) > 0
    inside = ~edge & figure
    _, nearest = cv2.distanceTransformWithLabels(
        (~inside).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL
    )
    body = np.zeros((nearest.max() + 1, 3), np.float32)
    body[nearest[inside]] = colour[inside]
    tint = np.maximum(body[nearest] - body[nearest][..., 1:2], 0)
    colour[edge] = np.minimum(colour, colour[..., 1:2] + tint)[edge]
    return Image.fromarray(np.dstack([colour, alpha * 255]).round().astype(np.uint8), "RGBA")


def cells(path: Path, columns: int, rows: int, full_height: int) -> list[Image.Image]:
    sheet = Image.open(path).convert("RGB")
    w, h = sheet.width / columns, sheet.height / rows
    if h < full_height:
        print(f"{path.name}: {sheet.width}x{sheet.height} is small, poses will be soft")
    return [
        sheet.crop((round(x * w), round(y * h), round((x + 1) * w), round((y + 1) * h)))
        for y in range(rows)
        for x in range(columns)
    ]


def pictures(inbox: Path, base: Path) -> dict[str, Image.Image]:
    """Every pose in the inbox. Smaller sheets win over all.png, and single pictures over both."""
    found = {}
    poses = [pose for sheet in SHEETS for pose in sheet]
    if (inbox / "all.png").exists():
        for pose, cell in zip(poses, cells(inbox / "all.png", 4, 3, 700), strict=True):
            canvas = Image.new("RGB", SIZE, MAGENTA)
            canvas.paste(cell.resize(CELL, Image.LANCZOS), (cell_left(base / f"{pose}.png"), 0))
            found[pose] = canvas
    for number, sheet in enumerate(SHEETS, 1):
        path = inbox / f"sheet-{number}.png"
        if path.exists():
            found.update(zip(sheet, cells(path, 2, 2, 900), strict=True))
    for pose in poses:
        if (inbox / f"{pose}.png").exists():
            found[pose] = Image.open(inbox / f"{pose}.png").convert("RGB")
    return found


def save(picture: Image.Image, path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    picture.save(path, quality=92, method=6)


def cut_look(look: str) -> None:
    base = YUE / "moonlight" if look in NO_GLASSES else YUE
    atlas = json.loads((base / "face.json").read_text("utf8"))
    faces = atlas["poses"]
    out = YUE / look
    for pose, picture in pictures(ROOT / "art-inbox" / look, base).items():
        resized = np.asarray(picture.resize(SIZE, Image.LANCZOS))
        face = faces.get(pose)
        aligned, score, report = align(resized, on_magenta(base / f"{pose}.png"), face_box(face))
        if score < MATCH and face:
            print(f"{pose:9} {report}  SKIPPED: the face does not match, redo it")
            continue
        if score < MATCH:
            aligned, report = resized, "no clear match, left where it was. Check it by eye"
        print(f"{pose:9} {report}")
        figure = cut_out(aligned)
        save(figure, out / f"{pose}.webp")
        if pose == "welcome":
            save(figure.crop((194, 40, 574, 420)).resize((160, 160), Image.LANCZOS), out / "thumb.webp")
    poses = [pose for sheet in SHEETS for pose in sheet]
    missing = [pose for pose in poses if not (out / f"{pose}.webp").exists()]
    if missing:
        sys.exit("Still missing: " + ", ".join(missing))
    atlas["image"] = "../moonlight/face.png" if look in NO_GLASSES else "../face.png"
    atlas["poses"] = {pose: face for pose, face in faces.items() if pose not in STILL.get(look, [])}
    (out / "face.json").write_text(json.dumps(atlas, indent=2) + "\n", "utf8")
    manifest = json.loads((YUE / "moonlight/manifest.json").read_text("utf8"))
    manifest["poses"] = {pose: f"{pose}.webp" for pose in manifest["poses"]}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", "utf8")


def cut_desk() -> None:
    for path in sorted((ROOT / "art-inbox/desk").glob("*.png")):
        item = cut_out(np.asarray(Image.open(path).convert("RGB")), pieces=True)
        # Trimmed, so that the bottom of the picture is where the item stands.
        item = item.crop(item.getchannel("A").point(lambda a: 255 * (a > 100)).getbbox())
        item.thumbnail((400, 400), Image.LANCZOS)
        save(item, YUE / "desk" / f"{path.stem}.webp")
        print(path.stem, item.size)


def cut_frames() -> None:
    for name, cell in zip(FRAMES, cells(ROOT / "art-inbox/frame/sheet-1.png", 3, 2, 400), strict=True):
        ring = cut_out(np.asarray(cell), pieces=True)
        solid = np.asarray(ring)[..., 3] > 128
        middle = np.array(solid.shape[::-1]) / 2
        y, x = np.nonzero(solid)
        radius = np.hypot(x - middle[0], y - middle[1])
        angle = ((np.arctan2(y - middle[1], x - middle[0]) + np.pi) * 180 / np.pi).astype(int) % 360
        inner = np.full(360, np.inf)
        np.minimum.at(inner, angle, radius)
        hole = np.median(inner[np.isfinite(inner)])
        reach = max(np.abs(x - middle[0]).max(), np.abs(y - middle[1]).max()) + 2
        half = max(hole / OPENING, reach)
        print(name, f"opening {hole / half:.0%}")
        box = (*(middle - half).round().astype(int), *(middle + half).round().astype(int))
        save(ring.crop(box).resize((192, 192), Image.LANCZOS), YUE / "frame" / f"{name}.webp")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    {"desk": cut_desk, "frame": cut_frames}.get(sys.argv[1], lambda: cut_look(sys.argv[1]))()
