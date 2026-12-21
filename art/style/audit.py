"""Read-only palette analysis. No source pixels or images are written."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
from PIL import Image

root = Path(__file__).resolve().parents[2]
base = root / "web/static/yue/v1"
groups = defaultdict(Counter)
counts = Counter()
samples = {}
regions = {
    "plaster": (.48,.15,.87,.49),
    "floor": (.48,.88,.68,.98),
    "desk": (.022,.788,.122,.834),
    "bookcase": (.745,.824,.947,.849),
    "mug": (.144,.722,.163,.753),
    "paper": (.233,.734,.26,.745),
    "metal": (.101,.31,.112,.52),
}


def fmt(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


def palette(freq, limit=6):
    selected = []
    for value, _ in freq.most_common():
        if all(sum((x-y)**2 for x,y in zip(other,value))>32**2 for other in selected):
            selected.append(value)
        if len(selected)>=limit:
            break
    return [fmt(v) for v in selected]


for file in sorted(base.rglob("*")):
    if file.suffix.lower() not in {".jpg",".webp",".png"}:
        continue
    group = file.parent.name
    if file.parent==base:
        group = "study" if file.stem.startswith("study-") else "default"
    counts[group]+=1
    with Image.open(file) as im:
        rgba = im.convert("RGBA")
        px = rgba.load()
        w,h = rgba.size
        if group=="study" and file.stem.endswith("landscape"):
            measurements = {}
            for key,(a,b,c,d) in regions.items():
                points = [px[x,y][:3] for x in range(int(a*w),int(c*w),3)
                          for y in range(int(b*h),int(d*h),3)]
                measurements[key]=fmt([sorted(ch)[len(ch)//2] for ch in zip(*points)])
            samples[file.name] = measurements
        for y in range(0,h,max(1,h//96)):
            for x in range(0,w,max(1,w//96)):
                *rgb,alpha = px[x,y]
                if alpha>224:
                    groups[group][tuple((v//16)*16+8 for v in rgb)]+=1

css = (root/"web/src/app.css").read_text(encoding="utf-8")
tokens = {}
for key,start in [("light",":root {"),("dark",":root[data-theme='dark'] {")]:
    block = css.split(start,1)[1].split("}",1)[0]
    tokens[key] = dict(re.findall(r"--(paper|ink|cinnabar|jade|sand): (#[a-f0-9]+)",block))
print(json.dumps(dict(counts=counts,study=samples,
                      families={k:palette(v) for k,v in groups.items()},ui=tokens),indent=2))
