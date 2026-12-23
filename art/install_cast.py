"""Put the approved expressions into the app, with the shared light added.

    python art/install_cast.py

Reads art-inbox/approved/NAME/POSE-faces and points the web app's art lists at the new pictures. The app may only ship
pictures it uses, so move replaced ones to art-inbox/retired.
"""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from sprite import light

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "web/static"
FOLDER = STATIC / "world/v2.6/cast"
CAST = {
    "chen-yu": "lean", "chen-yutong": "pencil", "grandma": "thermos", "lin-haoran": "strap", "xu-ning": "point",
    "lin-xia": "own",
}
# The square around the head, for contact pictures.
HEADS = {"Lin Haoran": ("lin-haoran", (150, 0, 700, 550)), "Xu Ning": ("xu-ning", (330, 0, 850, 520))}


def publish(picture, stem):
    data = io.BytesIO()
    picture.save(data, "WEBP", quality=92, method=6, alpha_quality=100)
    # The hash changes the address with the picture, so browsers never show an old copy.
    file = FOLDER / f"{stem}.{hashlib.sha256(data.getvalue()).hexdigest()[:10]}.webp"
    file.write_bytes(data.getvalue())
    return "/" + file.relative_to(STATIC).as_posix()


def export(name, pose):
    urls = []
    for path in sorted((ROOT / "art-inbox/approved" / name / f"{pose}-faces").glob("*.png")):
        picture = np.array(Image.open(path)).astype(np.float32)
        lit = light(picture[..., :3], picture[..., 3] / 255)
        lit = Image.fromarray(np.dstack([lit, picture[..., 3]]).clip(0, 255).astype(np.uint8))
        urls.append(publish(lit, f"{name}-{path.stem}"))
    return urls


def relink(path, swaps):
    text = path.read_text(encoding="utf-8")
    for old, new in swaps:
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    for old in FOLDER.glob("*.webp"):
        old.unlink()
    winter, story = (ROOT / "web/src/lib" / f"{name}-art.json" for name in ("winter", "story"))
    people = json.loads(winter.read_text(encoding="utf-8"))["cast"]
    volunteers = json.loads(story.read_text(encoding="utf-8"))["cast"]
    people |= {"lin-haoran": list(volunteers["Lin Haoran"].values())[:6], "xu-ning": list(volunteers["Xu Ning"].values())[:6]}
    swaps = [pair for name, pose in CAST.items() for pair in zip(people[name], export(name, pose), strict=True)]
    faces = dict(swaps)
    for name, (stem, box) in HEADS.items():
        face = Image.open(STATIC / faces[volunteers[name]["neutral"]][1:]).crop(box).resize((256, 256), Image.LANCZOS)
        swaps.append((volunteers[name]["contact"], publish(face, f"{stem}-contact")))
    relink(winter, swaps)
    relink(story, swaps)
