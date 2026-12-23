"""Score a batch of generated art for slop, 0 (keep) to 100 (redo).

    python art/review/slop.py sheet art-inbox/batches/NAME
    python art/review/slop.py score art-inbox/batches/NAME

`sheet` mixes the batch with known good and bad pictures under random numbers and writes
review.json to fill in. It also enlarges every picture in six sections. `score` rejects the review if a section has no
note on what was checked in it, or if the review failed to tell the known pictures apart. Sprites and memories also need
a note on each body part and accessory. Any fault means redo, and so does patchy shading on a sprite.
See art/skills/laoshi-art/SKILL.md for the rubric.
"""
import argparse
import json
import random
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ANCHORS = json.loads((ROOT / "art/review/anchors.json").read_text(encoding="utf-8"))

# Judged 0 to 3, where 3 is worst.
RUBRIC = {
    "sprite": ["stock_design", "neutral_posture", "same_face", "mechanical_line", "flat_light", "surface_filter"],
    "background": ["stock_place", "no_focal_point", "mechanical_line", "flat_light", "set_dressing", "surface_filter"],
    "memory": ["stock_place", "centred_product_shot", "mechanical_line", "flat_light", "blank_props", "surface_filter"],
}
FAULTS = {"anatomy", "proportions", "broken_object", "merged_objects", "impossible_light", "perspective", "fake_text",
          "off_model", "wrong_colour", "misplaced_accessory", "patchy_shading", "glossy_hair", "contradicts_story"}
SECTIONS = ["top left", "top middle", "top right", "bottom left", "bottom middle", "bottom right"]
BODY = ["hands and wrists", "elbows and shoulders", "head and neck", "eyes", "hair against the approved sprite",
        "accessories", "clothes against the approved sprite", "light direction"]
PARTS = {"sprite": SECTIONS + BODY, "background": SECTIONS, "memory": SECTIONS + BODY}

# (good, bad). Scenes: median of the hand-made references, then of the v2.5 art they were compared with.
# Sprites: Yue against the cast and across her poses, then the v2.5 cast against each other.
RANGES = {
    "weak_values": (56, 35),
    "no_darks": (0.47, 0.08),
    "beige": (0.26, 0.78),
    "shared_silhouette": (0.70, 0.90),
    "frozen_pose": (0.78, 0.95),
    # Flat Yue and Xia redraws, then the shaded poses the user turned down in December 2026.
    "patchy_shading": (24, 42),
}
FIX, REDO = 20, 35


def find(pattern):
    matches = sorted(ROOT.glob(pattern))
    if len(matches) != 1:
        raise SystemExit(f"Expected one file for {pattern}, found {len(matches)}")
    return matches[0]


def read(path, crop=None):
    image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise SystemExit(f"Cannot read {path}")
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    if crop:
        h, w = image.shape[:2]
        left, top, right, bottom = crop
        image = image[int(top * h):int(bottom * h), int(left * w):int(right * w)]
    return image


def lab(image):
    return cv2.cvtColor(image[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def scene_metrics(image):
    scale = 640 / max(image.shape[:2])
    pixels = lab(cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA))
    light, a, b = cv2.split(pixels)
    masses = cv2.GaussianBlur(light, (0, 0), 25)
    hue = np.degrees(np.arctan2(b, a))
    return {
        "weak_values": np.percentile(masses, 95) - np.percentile(masses, 5),
        "no_darks": (light < 22).mean(),
        "beige": ((hue > 35) & (hue < 100) & (np.hypot(a, b) > 5)).mean(),
    }


def silhouette(image):
    """The figure as a 400 px tall mask, centred on the head."""
    if image.shape[2] == 4 and image[..., 3].min() < 128:
        mask = image[..., 3] > 127
    else:
        pixels = lab(image)
        key = np.median(pixels[:12, :12].reshape(-1, 3), axis=0)
        mask = np.linalg.norm(pixels - key, axis=2) > 30
    if not mask.any():
        raise SystemExit("A sprite has no figure on a flat background")
    ys, xs = np.where(mask)
    mask = mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.uint8)
    mask = cv2.resize(mask, (round(mask.shape[1] * 400 / mask.shape[0]), 400), interpolation=cv2.INTER_NEAREST)
    head = int(np.where(mask[:100].any(axis=0))[0].mean())
    padded = np.pad(mask, ((0, 0), (400, 400)))
    return padded[:, head + 200:head + 600] > 0


def shadow_patches(image):
    """Separate areas of light and shade on the body, per 100,000 pixels. Random shadow shapes push it up."""
    image = cv2.resize(image, None, fx=1184 / image.shape[0], fy=1184 / image.shape[0], interpolation=cv2.INTER_AREA)
    pixels = lab(image)
    backdrop = np.median(pixels[:12, :12].reshape(-1, 3), axis=0)
    body = (np.linalg.norm(pixels - backdrop, axis=2) > 12).astype(np.uint8)
    body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((5, 5)))
    body[:430] = 0
    light = lab(cv2.pyrMeanShiftFiltering(image, 6, 10))[..., 0]
    edges = cv2.dilate((np.abs(cv2.Laplacian(light, cv2.CV_32F, ksize=3)) > 14).astype(np.uint8), np.ones((2, 2)))
    inside = (body > 0) & (edges == 0)
    levels = (light / 5).astype(int)
    count = 0
    for level in np.unique(levels[inside]):
        areas = cv2.connectedComponentsWithStats((inside & (levels == level)).astype(np.uint8), connectivity=4)[2]
        count += (areas[1:, cv2.CC_STAT_AREA] > 60).sum()
    return count / body.sum() * 1e5


def overlap(a, b):
    return (a & b).sum() / (a | b).sum()


def sprite_metrics(images):
    shapes = {e["file"]: silhouette(read(ROOT / e["file"])) for e in images}
    redrawn = {e["subject"] for e in images}
    roster = [(name, silhouette(read(find(path)))) for name, path in ANCHORS["roster"].items() if name not in redrawn]
    roster += [(e["subject"], shapes[e["file"]]) for e in images]
    metrics = {}
    for entry in images:
        shape, subject = shapes[entry["file"]], entry["subject"]
        metrics[entry["file"]] = {"shared_silhouette": max(overlap(shape, s) for name, s in roster if name != subject),
                                  "patchy_shading": shadow_patches(opaque(entry))}
        pose = entry.get("pose", entry["file"])
        poses = [shapes[e["file"]] for e in images if e["subject"] == subject and e.get("pose", e["file"]) != pose]
        if poses:
            metrics[entry["file"]]["frozen_pose"] = np.mean([overlap(shape, other) for other in poses])
    return metrics


def badness(name, value):
    good, bad = RANGES[name]
    return float(np.clip((value - good) / (bad - good), 0, 1))


def load_batch(folder):
    images = json.loads((folder / "batch.json").read_text(encoding="utf-8"))["images"]
    for entry in images:
        if entry["kind"] not in RUBRIC:
            raise SystemExit(f"Unknown kind {entry['kind']}")
        path = folder / entry["file"]
        entry["file"] = (path if path.exists() else find(entry["file"])).resolve().relative_to(ROOT).as_posix()
    return images


def opaque(entry):
    image = read(ROOT / entry["file"], entry.get("crop"))
    if image.shape[2] == 4:
        alpha = image[..., 3:] / 255
        image = (image[..., :3] * alpha + 190 * (1 - alpha)).astype(np.uint8)
    return image


def closeups(entry):
    """Six enlarged sections, overlapping so that nothing is only seen cut in half."""
    image = opaque(entry)
    h, w = image.shape[:2]
    tiles = []
    for top in (0, 0.44):
        for left in (0, 0.3, 0.6):
            part = image[int(top * h):int((top + 0.56) * h), int(left * w):int((left + 0.4) * w)]
            part = cv2.resize(part, (900, round(900 * part.shape[0] / part.shape[1])), interpolation=cv2.INTER_CUBIC)
            tiles.append(cv2.copyMakeBorder(part, 0, 8, 0, 8, cv2.BORDER_CONSTANT))
    height = min(t.shape[0] for t in tiles)
    return np.vstack([np.hstack([t[:height] for t in tiles[i:i + 2]]) for i in (0, 2, 4)])


def tile(entry, letter, size=(640, 480)):
    image = opaque(entry)
    scale = min(size[0] / image.shape[1], (size[1] - 30) / image.shape[0])
    image = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    canvas = np.full((size[1], size[0], 3), 190, np.uint8)
    left = (size[0] - image.shape[1]) // 2
    canvas[30:30 + image.shape[0], left:left + image.shape[1]] = image
    cv2.putText(canvas, f"{letter}  {entry['kind']}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    return canvas


def sheet(folder):
    if (folder / "review.json").exists():
        raise SystemExit("review.json already exists. Delete it to review again.")
    entries = load_batch(folder)
    used = {e["file"] for e in entries}
    for kind in sorted({e["kind"] for e in entries}):
        for truth in ("good", "bad"):
            choices = [a for a in ANCHORS[truth] if kind in a["kinds"]]
            choices = [{"file": find(a["file"]).relative_to(ROOT).as_posix(), "crop": a.get("crop")} for a in choices]
            choices = [a for a in choices if a["file"] not in used]
            if not choices:
                raise SystemExit(f"No unused {truth} anchor for {kind}")
            anchor = random.choice(choices)
            used.add(anchor["file"])
            entries.append({**anchor, "kind": kind, "anchor": truth})
    random.shuffle(entries)
    key = {f"{i + 1:02}": entry for i, entry in enumerate(entries)}
    (folder / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    blank = {n: {"kind": e["kind"], **dict.fromkeys(RUBRIC[e["kind"]]), "faults": [],
                 "checked": dict.fromkeys(PARTS[e["kind"]], ""), "note": ""} for n, e in key.items()}
    (folder / "review.json").write_text(json.dumps(blank, indent=1), encoding="utf-8")
    tiles = [tile(entry, n) for n, entry in key.items()]
    for page, start in enumerate(range(0, len(tiles), 9), 1):
        group = tiles[start:start + 9]
        group += [np.full_like(tiles[0], 190)] * (-len(group) % 3)
        rows = [np.hstack(group[i:i + 3]) for i in range(0, len(group), 3)]
        path = folder / f"blind-{page}.jpg"
        cv2.imencode(".jpg", np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(path)
        print(path)
    for number, entry in key.items():
        path = folder / f"close-{number}.jpg"
        cv2.imencode(".jpg", closeups(entry), [cv2.IMWRITE_JPEG_QUALITY, 90])[1].tofile(path)
        print(path)


def judged(number, answers, kind):
    marks = [answers[name] for name in RUBRIC[kind]]
    if any(mark not in (0, 1, 2, 3) for mark in marks):
        raise SystemExit(f"{number}: mark every check from 0 to 3")
    if unseen := [name for name in PARTS[kind] if not answers["checked"][name].strip()]:
        raise SystemExit(f"{number}: say what you checked in {', '.join(unseen)}")
    if unknown := set(answers["faults"]) - FAULTS:
        raise SystemExit(f"{number}: unknown faults {sorted(unknown)}")
    return sum(marks) / (3 * len(marks))


def score(folder):
    key = json.loads((folder / "key.json").read_text(encoding="utf-8"))
    review = json.loads((folder / "review.json").read_text(encoding="utf-8"))
    marks = {n: judged(n, review[n], entry["kind"]) for n, entry in key.items()}
    for kind in {e["kind"] for e in key.values()}:
        known = {e["anchor"]: marks[n] for n, e in key.items() if e["kind"] == kind and "anchor" in e}
        if known["bad"] - known["good"] < 0.25:
            raise SystemExit(f"Review rejected: the known good and bad {kind} got {known['good']:.0%} and {known['bad']:.0%}. "
                             "Delete review.json and review again.")
    entries = {n: e for n, e in key.items() if "anchor" not in e}
    sprites = sprite_metrics([e for e in entries.values() if e["kind"] == "sprite"])
    results = []
    for number, entry in entries.items():
        metrics = sprites.get(entry["file"]) or scene_metrics(read(ROOT / entry["file"]))
        measured = {name: badness(name, value) for name, value in metrics.items()}
        # Good measurements never excuse a picture that looks generated. They can only make it worse.
        judgement = 100 * marks[number]
        total = round(max(judgement, 0.6 * judgement + 40 * np.mean(list(measured.values()))))
        faults = review[number]["faults"]
        if measured.get("patchy_shading") == 1 and "patchy_shading" not in faults:
            faults = [*faults, "patchy_shading"]
        verdict = "redo" if total >= REDO or faults else "fix" if total >= FIX else "keep"
        results.append({
            "file": entry["file"], "kind": entry["kind"], "score": total, "verdict": verdict, "faults": faults,
            "measured": {name: round(value, 2) for name, value in measured.items()},
            "judged": {name: review[number][name] for name in RUBRIC[entry["kind"]]}, "note": review[number]["note"],
        })
    results.sort(key=lambda r: -r["score"])
    batch = round(np.mean([r["score"] for r in results]))
    redo = sum(r["verdict"] == "redo" for r in results) / len(results)
    if batch >= REDO or redo > 0.5:
        verdict = "REDO THE BATCH"
    elif redo:
        verdict = "REDO THE MARKED IMAGES"
    elif any(r["verdict"] == "fix" for r in results):
        verdict = "FIX THE MARKED IMAGES"
    else:
        verdict = "READY FOR YOUR PICK"
    report = {"score": batch, "verdict": verdict, "images": results}
    (folder / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for r in results:
        print(f"{r['score']:3}  {r['verdict']:4}  {Path(r['file']).name.split('.')[0]:32} {', '.join(r['faults']) or r['note']}")
    for kind in RUBRIC:
        scores = [r["score"] for r in results if r["kind"] == kind]
        if scores:
            print(f"{kind}: {np.mean(scores):.0f}")
    print(f"SLOP SCORE {batch}: {verdict}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["sheet", "score"])
    parser.add_argument("batch", type=Path)
    args = parser.parse_args()
    {"sheet": sheet, "score": score}[args.command](args.batch.resolve())
