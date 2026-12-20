"""Stage Gemini's two 3x2 JPEGs per outfit. Review preview.png before --apply."""
import argparse
import json
import runpy
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

helper = runpy.run_path(str(Path(__file__).with_name("cut-enhanced.py")))
art = helper["art"]
root = art["ROOT"] / "art-inbox/gemini-3x2"
looks = ["festival", "hanfu", "rain", "weekend", "winter"]
# These poses use a different head angle on the new sheets.
angles = {("winter", "proud"): "welcome", ("rain", "proud"): "welcome",
          ("rain", "read"): "proud"}


def stage(look):
    folder = root / look
    out = folder / "staged"
    out.mkdir(exist_ok=True)
    base = art["YUE"] / "moonlight" if look in art["NO_GLASSES"] else art["YUE"]
    atlas = json.loads((base / "face.json").read_text())
    atlas["image"] = "../" + ("moonlight/" if base != art["YUE"] else "") + "face.png"
    original = atlas["poses"]
    faces = atlas["poses"] = {}
    patches = Image.open(base / "face.png").convert("RGBA")
    preview = Image.new("RGB", (4*280, 3*380), "#b6adb0")
    sheets = sorted(folder.glob("*.jpeg"))
    if len(sheets) != 2:
        raise ValueError(f"{look} requires two JPEGs")
    cells = [cell for f in sheets for cell in art["cells"](f, 3, 2, 1024)]
    for i, (pose, cell) in enumerate(zip(helper["poses"], cells, strict=True)):
        ref = angles.get((look, pose), pose)
        face = original.get(ref) if pose not in art["STILL"].get(look, []) else None
        path = out / (pose + ".webp")
        if pose == "book":
            shutil.copyfile(folder / "book.webp", path)
        else:
            # Discard JPEG bleed across the horizontal seam. Pad the sides so
            # affine edge replication cannot stretch a neighbouring fingertip.
            rgb = np.asarray(cell).copy()
            rgb[:10] = art["MAGENTA"]
            rgb = rgb[:-6]
            canvas = Image.new("RGB", (cell.width + 128, len(rgb)), art["MAGENTA"])
            canvas.paste(Image.fromarray(rgb), (64, 0))
            if face:
                target = art["on_magenta"](base / (ref + ".png"))
                aligned, score = helper["register"](np.asarray(canvas), target, art["face_box"](face))
                print(look, pose, round(score, 3), flush=True)
                if score < art["MATCH"]:
                    raise ValueError(f"Check {look}/{pose} alignment")
            else:
                aligned = np.asarray(canvas.resize(art["SIZE"], Image.Resampling.LANCZOS))
            figure = art["cut_out"](aligned)
            if face:
                figure = helper["match_face"](figure, target, face)
            figure.save(path, quality=97, method=5)
            if pose == "welcome":
                figure.crop((194,40,574,420)).resize((160,160), Image.Resampling.LANCZOS).save(
                    out / "thumb.webp", quality=97)
        image = Image.open(path).convert("RGBA")
        x, y = i % 4 * 280, i // 4 * 380
        small = image.resize((210,280))
        preview.paste(small, (x+35,y), small)
        if face:
            faces[pose] = face
            left, top, right, bottom = art["face_box"](face)
            for j, state in enumerate(["rest", "open"]):
                frame = image.copy()
                for part, key in [("eyes", "closed"), ("mouth", state)]:
                    if part == "eyes" and not j:
                        continue
                    a,b,w,h = face[part][key]
                    frame.alpha_composite(patches.crop((a,b,a+w,b+h)), tuple(face[part]["at"]))
                patch = frame.crop((left-12,top-5,right+12,bottom+5)).resize((140,96))
                preview.paste(patch, (x+j*140,y+280), patch)
    preview.save(folder / "preview.png")
    atlas["poses"] = {key: faces[key] for key in original if key in faces}
    (out / "face.json").write_text(json.dumps(atlas, indent=2) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("looks", nargs="*", default=looks)
    parser.add_argument("--apply", action="store_true", help="Install already reviewed staged files")
    args = parser.parse_args()
    for name in args.looks:
        if name not in looks:
            parser.error(f"Unknown look {name}")
        if args.apply:
            for file in [p + ".webp" for p in helper["poses"] + ["thumb"]] + ["face.json"]:
                shutil.copyfile(root / name / "staged" / file, art["YUE"] / name / file)
        else:
            stage(name)
