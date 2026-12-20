"""Slice a magenta 4 x 3 sheet from art-inbox/enhanced/<outfit>.png.

python web/scripts/cut-enhanced.py festival [--apply]
For a 2 x 2 sheet named festival-batch1.png, add --batch 1 (or 2 or 3).
Review the staged images in art-inbox/enhanced/<outfit>/ before applying.
The standalone book is retained unless --include-book is passed.
"""
import argparse
import json
import runpy
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageFilter

art = runpy.run_path(str(Path(__file__).with_name("cut-art.py")))
root = art["ROOT"] / "art-inbox/enhanced"
size = art["SIZE"]
poses = sum(art["SHEETS"], [])


def register(rgb, target, box):
    x, y, r, b = box
    gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
    sample = cv.cvtColor(target[y:b, x:r], cv.COLOR_RGB2GRAY)
    best = (-1, 1, 0, 0)
    # Locate the face only in the head area. Searching just this ROI also
    # keeps the alignment pass inexpensive for a whole wardrobe.
    for scale in np.arange(.82, 1.221, .005):
        tile = cv.resize(sample, None, fx=1/scale, fy=1/scale, interpolation=cv.INTER_LINEAR)
        region = gray[:430, 140:640]
        _, score, _, (u, v) = cv.minMaxLoc(cv.matchTemplate(region, tile, cv.TM_CCOEFF_NORMED))
        best = max(best, (score, scale, u + 140, v))
    score, scale, u, v = best
    matrix = np.float32([[scale, 0, x-u*scale], [0, scale, y-v*scale]])
    out = cv.warpAffine(rgb, matrix, size, flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    return out, score


def match_face(figure, target, face):
    """Keep the original high-detail features under the matching blink and speech atlas."""
    x, y, r, b = art["face_box"](face)
    margin = 28
    area = np.s_[y-margin:b+margin, x-margin:r+margin]
    original = target[area].astype(np.float32)
    current = np.array(figure)
    tile = current[area]
    mask = np.zeros(tile.shape[:2], np.float32)
    for key, frame in [("eyes", "closed"), ("mouth", "rest")]:
        px, py = face[key]["at"]
        _, _, w, h = face[key][frame]
        center = (px-x+margin+w//2, py-y+margin+h//2)
        cv.ellipse(mask, center, (w//2+4, h//2+9), 0, 0, 360, 1, -1)
    mask = cv.GaussianBlur(mask, (0,0), 6)
    # Avoid transferring a background or accessory along the outside edge.
    solid = (np.minimum(original[...,0],original[...,2])-original[...,1] < 95)
    valid = cv.erode((solid & (tile[...,3] > 245)).astype(np.float32), np.ones((7,7),np.uint8))
    weight = (mask * valid)[...,None]
    tile[...,:3] = np.round(weight*original + (1-weight)*tile[...,:3])
    return Image.fromarray(current)


def process(look, apply, batch=None, include_book=False):
    folder = art["YUE"] / look
    base = art["YUE"] / "moonlight" if look in art["NO_GLASSES"] else art["YUE"]
    faces = json.loads((folder/"face.json").read_text())["poses"]
    stem = f"{look}-batch{batch}" if batch else look
    selected = art["SHEETS"][batch-1] if batch else poses
    stage = root / stem
    stage.mkdir(exist_ok=True)
    sheet = Image.open(root/f"{stem}.png").convert("RGB")
    cols, rows = (2, 2) if batch else (4, 3)
    w, h = sheet.width/cols, sheet.height/rows
    bands = len(selected)//4
    preview = Image.new("RGB", (640, 200*bands+12+61*bands), "#decfbf")
    detail = Image.new("RGB", (840, 80*bands), "#decfbf")
    for i, pose in enumerate(selected):
        j, k = i % cols, i // cols
        tile = sheet.crop((round(j*w), round(k*h), round((j+1)*w), round((k+1)*h)))
        # Stop any sliver from the following row being stretched at the hem.
        tile = tile.crop((0, 0, tile.width, tile.height-3))
        cell = tile.resize((615, 1018), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", size, art["MAGENTA"])
        ref = base/f"{pose}.png"
        canvas.paste(cell, (art["cell_left"](ref), 0))
        rgb = np.array(canvas)
        rgb[-8:] = rgb[-9]
        face = faces.get(pose)
        target = art["on_magenta"](ref)
        aligned, score = register(rgb, target, art["face_box"](face))
        print(f"{pose}: {score:.2f}", end="  ")
        if not face:
            aligned = rgb
        figure = art["cut_out"](aligned)
        alpha = figure.getchannel("A")
        figure = figure.convert("RGB").filter(ImageFilter.UnsharpMask(1.1, 38, 4))
        figure.putalpha(alpha)
        if face:
            if score < .80:
                raise ValueError(f"{look}/{pose} needs manual face alignment")
            figure = match_face(figure, target, face)
        figure.save(stage/f"{pose}.webp", quality=96, method=5)
        j, k = i % 4, i // 4
        small = figure.resize((150,200), Image.Resampling.LANCZOS)
        preview.paste(small, (j*160+5,k*200), small)
        if pose == "welcome":
            figure.crop((194,40,574,420)).resize((160,160), Image.Resampling.LANCZOS).save(
                stage/"thumb.webp", quality=96)
        if face:
            animated = figure.copy()
            atlas = Image.open(base/"face.png").convert("RGBA")
            for name, state in [("eyes","closed"), ("mouth","open")]:
                a = face[name]
                x,y,tw,th = a[state]
                animated.alpha_composite(atlas.crop((x,y,x+tw,y+th)), tuple(a["at"]))
            x,y = face["eyes"]["at"]
            box = (x-17,y-15,x+193,y+145)
            for n, frame in enumerate((figure,animated)):
                patch = frame.crop(box).resize((105,80))
                detail.paste(patch, (j*210+n*105,k*80), patch)
    print()
    preview.paste(detail.resize((640,61*bands)), (0,200*bands+12))
    preview.save(root/f"{stem}-check.png")
    if apply:
        for name in selected + (["thumb"] if "welcome" in selected else []):
            if name != "book" or include_book:
                (folder/f"{name}.webp").write_bytes((stage/f"{name}.webp").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("look", nargs="+", choices=["festival","hanfu","rain","weekend","winter"])
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--batch", type=int, choices=(1, 2, 3))
    parser.add_argument("--include-book", action="store_true")
    args = parser.parse_args()
    for outfit in args.look:
        process(outfit, args.apply, args.batch, args.include_book)
