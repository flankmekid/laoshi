"""Put the approved places and memories into the app, cropped from the wide pictures.

    python art/install_scenes.py

Reads art-inbox/approved/scenes, points the web app's art lists at the new pictures and moves the ones they replace to
art-inbox/retired. The numbers below are the left edge of each phone crop in the approved picture.
"""
import hashlib
import io
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "web/static"
LISTS = ROOT / "web/src/lib"
PLACES = {
    "a02-first-night": ("a02-first-night", 700), "a02-residence-office": ("a02-residence-office", 740),
    "a03-doorway": ("a03-doorway", 850), "a03-noodle-shop": ("a03-noodle-shop", 760),
    "a03-shared-desk": ("a03-shared-desk", 530), "a03-west-lake": ("a03-west-lake", 790), "a04-arch": ("a04-arch", 520),
    "a04-teahouse": ("a04-teahouse", 760), "a05-tea-stall": ("a05-tea-stall", 330),
    "a06-bar-scout": ("a06-bar-scout", 840), "a06-copy-shop": ("a06-copy-shop", 560),
    "a06-lake-rain": ("lake-rain", 190), "a06-rain-bus": ("a06-rain-bus", 620), "w01-setup": ("w01-setup", 440),
    "w02-show-rack": ("w02-show-rack", 320), "w02-show-tables": ("w02-show-tables", 220),
    "w02-window-seat": ("window-seat", 880), "w03-last-shop": ("w03-last-shop", 570), "w04-page-97": ("w04-page-97", 780),
    "w05-grandma-dinner": ("w05-grandma-dinner", 540), "w06-courtyard": ("courtyard", 1040),
    "w06-fireworks": ("courtyard-firework", 130), "w06-kitchen": ("w06-kitchen", 480),
    "w06-last-hand": ("w06-last-hand", 480),
}
ARRIVAL = {
    "airport": ("a01-airport", 1000), "metro": ("a01-metro", 480), "passage": ("a01-passage", 790),
    "printshop": ("a01-printshop", 650),
}
# The wide and the tall key in story-art.json. The last one is only seen wide.
STORY = {
    ("yue.day.landscape", "yue.day.portrait"): ("yue-day", 350),
    ("yue.night.landscape", "yue.night.portrait"): ("yue-night", 350),
    ("a01.arrival.v", "a01.arrival.p"): ("a01-arrival", 680),
    ("gate.wide.v", "gate.wide.p"): ("gate", 560),
    ("gate.close.v", "gate.close.p"): ("gate-close", 560),
    ("p01.window_memory",): ("p01-roofs", 0),
    ("p01.window_night",): ("p01-window", 0),
}
MEMORIES = {
    "a02-bedside": ("memory-bedside", 0), "a02-window": ("memory-window", 0), "a03-prints": ("memory-prints", 0),
    "a04-lids": ("memory-lids", 0), "a05-cards": ("grandma-over", 320), "a05-celadon": ("memory-celadon", 0),
    "a05-chipped-cup": ("memory-cup", 0), "a06-ticket-haoran": ("memory-ticket", 0), "a06-ticket-ning": ("ning-bus", 160),
    "w01-seating-plan": ("memory-seating", 0), "w02-headphones": ("memory-headphones", 0),
    "w02-repeat": ("memory-repeat", 0), "w02-sketchbook": ("yutong-book", 160), "w03-recipe": ("memory-recipe", 0),
    "w04-calendar": ("memory-calendar", 0), "w04-manuscript": ("memory-manuscript", 0),
    "w05-photo-timer": ("memory-timer", 0), "w06-red-boat": ("memory-redboat", 0), "w06-spoon": ("memory-spoon", 0),
}
PHOTOS = {"Lin Haoran": "first-day-haoran", "Xu Ning": "first-day-ning"}
MEMORY = {"full": (1200, 900), "thumb": (360, 270)}
WIDE = {"desktop": (1920, 1080), "mobile": (960, 540)}


def cut(name, x, sizes):
    """Crop the largest box of the wanted shape from x and return it at each size as WebP bytes."""
    picture = Image.open(ROOT / f"art-inbox/approved/scenes/{name}.png").convert("RGB")
    across, down = next(iter(sizes.values()))
    width = min(picture.width, picture.height * across // down)
    height = width * down // across if width == picture.width else picture.height
    top = (picture.height - height) // 2
    box = picture.crop((x, top, x + width, top + height))
    for size, shape in sizes.items():
        data = io.BytesIO()
        box.resize(shape, Image.LANCZOS).save(data, "WEBP", quality=90, method=6)
        yield size, data.getvalue()


def publish(group, key, files):
    urls = {}
    for size, data in files:
        # The hash changes the address with the picture, so browsers never show an old copy.
        file = STATIC / "world/v2.6" / group / f"{key}-{size}.{hashlib.sha256(data).hexdigest()[:10]}.webp"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        urls[size] = "/" + file.relative_to(STATIC).as_posix()
    return urls


def retire(url):
    old = STATIC / url[1:]
    kept = ROOT / "art-inbox/retired" / old.relative_to(STATIC / "world")
    kept.parent.mkdir(parents=True, exist_ok=True)
    old.replace(kept)


def links(art):
    return set(re.findall(r'/world/[^"]+', json.dumps(art)))


if __name__ == "__main__":
    lists = {name: LISTS / f"{name}-art.json" for name in ("winter", "arrival", "story")}
    art = {name: json.loads(path.read_text(encoding="utf-8")) for name, path in lists.items()}
    before = links(art)
    for key, (name, x) in PLACES.items():
        files = [*cut(name, 0, WIDE), *cut(name, x, {"portrait": (720, 1280)})]
        art["winter"]["backgrounds"][key] = publish("backgrounds", key, files)
    for key, place in MEMORIES.items():
        art["winter"]["inserts"][key] = publish("inserts", key, cut(*place, MEMORY))
    for name, picture in PHOTOS.items():
        art["story"]["cast"][name]["photo"] = publish("inserts", picture, cut(picture, 0, MEMORY))
    for key, (name, x) in ARRIVAL.items():
        files = [*cut(name, 0, WIDE), *cut(name, x, {"portrait": (720, 1280)})]
        art["arrival"][key] = publish("story", f"a01-{key}", files)
    for (wide, *tall), (name, x) in STORY.items():
        art["story"]["story"][wide] = {"image": publish("story", wide, cut(name, 0, WIDE))}
        for key in tall:
            files = cut(name, x, {"desktop": (1080, 1920), "mobile": (540, 960)})
            art["story"]["story"][key] = {"image": publish("story", key, files)}
    for url in before - links(art):
        retire(url)
    for name, path in lists.items():
        path.write_text(json.dumps(art[name], indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
