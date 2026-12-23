"""Put Yue's approved poses into the app, with the shared light, blinks and speech.

    python art/install_yue.py

Reads art-inbox/approved/yue/OUTFIT/POSE.png and the same pose with half and closed eyes and a rest, parted and open mouth.
Each face atlas holds only the pixels that differ from the pose.
"""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from sprite import light

ROOT = Path(__file__).resolve().parents[1]
YUE = ROOT / "web/static/yue/v1"
OUTFITS = ("calligraphy", "moonlight", "rain", "weekend", "winter", "festival", "hanfu")
STATES = {"eyes": ("half", "closed"), "mouth": ("rest", "parted", "open")}
# Her head in the welcome pose, for the shop.
THUMB = (225, 0, 665, 440)
GAP = 2


def lit(path):
    picture = np.array(Image.open(path)).astype(np.float32)
    # The cut-out leaves white specks where her hair meets the top edge.
    picture[:2][picture[:2, :, :3].min(2) > 90] = 0
    return np.dstack([light(picture[..., :3], picture[..., 3] / 255), picture[..., 3]]).clip(0, 255).astype(np.uint8)


def patches(pose, states):
    """Cut each state to the box around every change, clear where the pose already looks the same."""
    changed = [cv2.dilate((state != pose).any(2).astype(np.uint8), np.ones((3, 3))) for state in states]
    x, y, width, height = cv2.boundingRect(np.maximum.reduce(changed))
    box = np.s_[y:y + height, x:x + width]
    return (x, y), [np.dstack([state[box][..., :3], change[box] * 255]) for state, change in zip(states, changed)]


def pack(faces):
    """Lay the patches out with one row for each pose."""
    atlas = {"image": "face.png", "poses": {}}
    placed, top = [], GAP
    for pose, parts in faces.items():
        left, tallest = GAP, 0
        atlas["poses"][pose] = {}
        for part, (at, cuts) in parts.items():
            entry = atlas["poses"][pose][part] = {"at": at}
            for state, cut in zip(STATES[part], cuts):
                height, width = cut.shape[:2]
                entry[state] = (left, top, width, height)
                placed.append((left, top, cut))
                left, tallest = left + width + GAP, max(tallest, height)
        top += tallest + GAP
    sheet = np.zeros((top, GAP + max(left + cut.shape[1] for left, _, cut in placed), 4), np.uint8)
    for left, y, cut in placed:
        sheet[y:y + cut.shape[0], left:left + cut.shape[1]] = cut
    return atlas, sheet


def install(outfit):
    source = ROOT / "art-inbox/approved/yue" / outfit
    folder = YUE if outfit == "calligraphy" else YUE / outfit
    faces = {}
    for pose, name in json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["poses"].items():
        picture = lit(source / f"{pose}.png")
        Image.fromarray(picture).save(folder / name, quality=92, method=6, optimize=True)
        if pose == "welcome":
            head = Image.fromarray(picture).crop(THUMB).resize((160, 160), Image.LANCZOS)
            head.save(folder / "thumb.webp", quality=90, method=6)
        if (source / f"{pose}-half.png").exists():
            faces[pose] = {
                part: patches(picture, [lit(source / f"{pose}-{state}.png") for state in states])
                for part, states in STATES.items()
            }
    atlas, sheet = pack(faces)
    Image.fromarray(sheet).save(folder / "face.png", optimize=True)
    (folder / "face.json").write_text(json.dumps(atlas, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(install, OUTFITS))
