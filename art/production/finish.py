"""Validation and export for produce.py. Runs in ordinary Python with Pillow, NumPy and OpenCV."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

BATCH = Path(__file__).resolve().parent / "v2.4"
PAPER, INK = (243, 234, 219), (24, 20, 15)


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255


def over(base, top):
    """Straight-alpha 'over', the same blend the runtime uses for every layer."""
    a = top[..., 3:]
    out_a = a + base[..., 3:] * (1 - a)
    rgb = (top[..., :3] * a + base[..., :3] * base[..., 3:] * (1 - a)) / np.maximum(out_a, 1e-6)
    return np.concatenate([rgb, out_a], -1)


def records(masters):
    for path in sorted(masters.glob("*/*/record.json")):
        yield path.parent, json.loads(path.read_text(encoding="utf-8"))


def stack(masters, group, shown, light):
    layers = sorted((r["order"], folder) for folder, r in records(masters)
                    if folder.parent.name == group and r["kind"] == "layer" and r["layer"] in shown
                    and r["id"].startswith(f"player.d.{light}."))
    missing = set(shown) - {Path(f).name.split(f"player.d.{light}.")[-1] for _, f in layers}
    if missing:
        return None, sorted(missing)
    out = None
    for _, folder in layers:
        layer = load(folder / "preview.png")
        out = layer if out is None else over(out, layer)
    return out, []


def on(colour, img):
    bg = np.ones_like(img[..., :3]) * np.array(colour) / 255
    return img[..., :3] * img[..., 3:] + bg * (1 - img[..., 3:])


def validate(masters):
    report, sheets = [], BATCH / "validation"
    sheets.mkdir(parents=True, exist_ok=True)
    for folder, rec in records(masters):
        if not rec.get("reference"):
            continue
        group, light = folder.parent.name, rec["id"].split(".")[2]
        stacked, missing = stack(masters, group, rec["shown"], light)
        if missing:
            report.append(dict(id=rec["id"], status="missing layers", missing=missing))
            continue
        full = load(folder / "preview.png")
        if stacked.shape != full.shape:  # proof-size references check full-size layers
            premul = np.concatenate([stacked[..., :3] * stacked[..., 3:], stacked[..., 3:]], -1)
            small = cv2.resize(premul, full.shape[1::-1], interpolation=cv2.INTER_AREA)
            stacked = np.concatenate([small[..., :3] / np.maximum(small[..., 3:], 1e-6), small[..., 3:]], -1)
        room = full[..., 3] > .5
        diff = np.abs(on(PAPER, stacked) - on(PAPER, full)) * 255
        mae = float(diff[room].mean())
        alpha = float(np.abs(stacked[..., 3] - full[..., 3]).mean() * 255)
        bad = float((diff.max(-1)[room] > 16).mean())
        report.append(dict(id=rec["id"], mae=round(mae, 3), alpha_mae=round(alpha, 3), share_over_16=round(bad, 4),
                           size=rec["size"], status="pass" if mae < 2.55 and alpha < 2.55 else "fail"))
        heat = np.clip(diff.max(-1) * 8, 0, 255).astype(np.uint8)
        row = [on(PAPER, full), on(PAPER, stacked), on(INK, stacked)]
        img = np.concatenate([(np.clip(r, 0, 1) * 255).astype(np.uint8) for r in row]
                             + [np.repeat(heat[..., None], 3, -1)], 1)
        Image.fromarray(img).resize((img.shape[1] // 2, img.shape[0] // 2)).save(sheets / f"{rec['id']}.jpg", quality=88)
    (sheets / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for r in report:
        print(r)
    return report


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def polygon(solid, tolerance=.004):
    """Outline of what a player can tap: the piece itself, never its shadow. Normalized 0 to 1."""
    h, w = solid.shape
    mask = (solid > .5).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    found, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    shapes = []
    for c in sorted(found, key=cv2.contourArea, reverse=True):
        if cv2.contourArea(c) < .0004 * w * h:
            break
        c = cv2.approxPolyDP(c, tolerance * max(w, h), True)
        shapes.append([[round(float(x) / w, 4), round(float(y) / h, 4)] for x, y in c[:, 0]])
    if not shapes and found:  # a piece too small to trace, such as a mug, gets a tappable box
        x, y, bw, bh = cv2.boundingRect(max(found, key=cv2.contourArea))
        cx, cy, half = (x + bw / 2) / w, (y + bh / 2) / h, max(bw / w, bh / h, .04) / 2
        shapes.append([[round(cx + dx * half, 4), round(cy + dy * half, 4)] for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return shapes


# ---------------------------------------------------------------- export

RUNTIME = BATCH / "runtime" / "world" / "v2.4"
URL = "/world/v2.4/"
RENDERS = BATCH.parents[1] / "renders"
ITEMS = {  # item: (display, pinyin, gloss, example, translation, alt text)
    "desk": ("书桌", "shūzhuō", "desk", "书桌上有一本书。", "There is a book on the desk.", "A walnut writing desk under the window"),
    "seat": ("凳子", "dèngzi", "stool", "这张凳子很轻。", "This stool is very light.", "A round stool with a rust cushion"),
    "bed": ("床", "chuáng", "bed", "我想睡觉了。", "I want to go to sleep.", "A single bed with a sage duvet"),
    "books": ("书架", "shūjià", "bookshelf", "书架上有很多书。", "There are many books on the bookshelf.", "A tall bookcase full of books"),
    "lamp": ("台灯", "táidēng", "desk lamp", "请打开台灯。", "Please turn on the desk lamp.", "A round paper lamp on a turned stand"),
    "rug": ("地毯", "dìtǎn", "rug", "地毯很软。", "The rug is soft.", "A round coiled jute rug"),
    "scroll": ("挂画", "guàhuà", "hanging painting", "我喜欢这幅挂画。", "I like this hanging painting.", "A hanging scroll of misty mountains"),
    "plant": ("盆栽", "pénzāi", "potted plant", "我给盆栽浇水。", "I water the potted plant.", "A rubber plant in a terracotta pot"),
    "tea": ("茶具", "chájù", "tea set", "这是奶奶送的茶具。", "This is the tea set Grandma gave me.", "A celadon teapot and six cups on a tray"),
    "renovation_trim": ("窗框", "chuāngkuàng", "window frame", "窗框是木头做的。", "The window frame is made of wood.", "Walnut window frame and skirting"),
    "journal": ("笔记本", "bǐjìběn", "notebook", "我把生词写在笔记本上。", "I write new words in my notebook.", "An open notebook with a pencil"),
    "mug": ("马克杯", "mǎkèbēi", "mug", "马克杯里有茶。", "There is tea in the mug.", "A blue mug"),
}
STARTER_ITEMS = {"desk", "seat", "bed", "books", "lamp"}
ACTIONS = {"desk": "learn", "seat": "inspect", "bed": "lighting", "books": "notebook", "lamp": "lighting", "rug": "inspect",
           "scroll": "inspect", "plant": "water", "tea": "keepsake", "renovation_trim": "inspect", "shell": None}


def webp(img, dest, size=None, lossless=False):
    """Save once under a content hash, so the URL changes whenever the picture does."""
    if size and img.size != size:
        img = img.resize(size, Image.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp.webp")
    img.save(tmp, "WEBP", lossless=lossless, quality=86, method=6, alpha_quality=92, exact=False)
    digest = sha(tmp)[:10]
    final = dest.with_name(f"{dest.stem}.{digest}.webp")
    tmp.replace(final)
    return dict(url=URL + final.relative_to(RUNTIME).as_posix(), bytes=final.stat().st_size, width=img.width,
                height=img.height, sha256=sha(final))


def sizes(img, steps):
    return {name: (round(img.width * k), round(img.height * k)) for name, k in steps.items()}


def crop_layer(path):
    """Trim transparent margins and remember where the crop sits on the full canvas."""
    img = Image.open(path).convert("RGBA")
    box = img.getchannel("A").point(lambda v: 255 * (v > 1)).getbbox() or (0, 0, 1, 1)
    pad = 2
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(img.width, box[2] + pad), min(img.height, box[3] + pad))
    w, h = img.size
    rect = [round(box[0] / w, 5), round(box[1] / h, 5), round((box[2] - box[0]) / w, 5), round((box[3] - box[1]) / h, 5)]
    return img.crop(box), rect, (w, h)


def deliver(img, dest, canvas_scale=(1, .5), lossless=False):
    """Desktop at master size, mobile at half."""
    out = {}
    for name, k in zip(("desktop", "mobile"), canvas_scale):
        out[name] = webp(img, dest.with_name(f"{dest.name}-{name}"), (max(1, round(img.width * k)),
                                                                      max(1, round(img.height * k))), lossless)
    return out


def export(masters):
    import shutil
    shutil.rmtree(RUNTIME, ignore_errors=True)
    manifest = dict(version="2.4.0", style="laoshi-study-v2", blend="normal straight alpha, draw in `order`",
                    rooms={}, story={}, items={}, map=None, dictionary={})
    private = []
    recs = {r["id"]: (folder, r) for folder, r in records(masters)}
    # Player studio, camera D.
    layers = []
    for rid, (folder, r) in sorted(recs.items()):
        if not rid.startswith("player.d.") or r["kind"] != "layer":
            continue
        light = rid.split(".")[2]
        section = r["layer"]
        item, socket, *stage = section.split(".") + [None]
        img, rect, canvas = crop_layer(folder / "preview.png")
        solid = np.asarray(Image.open(folder / "solid.png").convert("L"), dtype=np.float32) / 255
        dest = RUNTIME / "rooms/player" / light / section.replace(".", "-")
        files = deliver(img, dest)
        slot = r["slots"].get(section, {})
        layers.append(dict(
            id=rid, item=item, socket=socket, stage=stage[0] if stage else None, lighting=light, variant=section,
            camera="D", canvas=list(canvas), crop=rect, files=files, order=r["order"],
            host=(r["receivers"][1] if len(r["receivers"]) > 1 else ("shell" if item != "shell" else None)),
            pivot=slot.get("uv"), hit=None if item == "shell" else polygon(solid),
            ownership=None if item == "shell" else f"room.player.{item}", starter=item in STARTER_ITEMS,
            action=ACTIONS.get(item), alt=ITEMS[item][5] if item in ITEMS else "The player's studio, empty",
            locked=item == "tea", fallback=f"player.d.{light}.full.starter" if item != "shell" else None))
        private.append(dict(id=rid, source=str(folder.relative_to(BATCH)), inputs=r.get("inputs"), toolkit=r.get("source"),
                            samples=r["samples"], seconds=r["seconds"], blender=r["blender"]))
    references = {}
    for rid in ("player.d.day.full.starter", "player.d.night_lamp_left.full.starter"):
        if rid in recs:
            img = Image.open(recs[rid][0] / "preview.png").convert("RGBA")
            references[rid.split(".")[2]] = deliver(img, RUNTIME / "rooms/player" / "fallback" / rid.split(".")[2])
    masks = {}
    for rid, (folder, r) in recs.items():
        if r["kind"] == "mask" and rid.startswith("player.d."):
            masks[rid.split(".")[2]] = deliver(Image.open(folder / "preview.png").convert("L"),
                                               RUNTIME / "fx/player" / f"window-{rid.split('.')[2]}", lossless=True)
    manifest["rooms"]["player"] = dict(camera="D", canvas=[1920, 1920], lightings=sorted({l["lighting"] for l in layers}),
                                       starter_fallback=references, window_masks=masks,
                                       layers=sorted(layers, key=lambda l: (l["lighting"], l["order"], l["id"])))
    # Yue's study visit, camera D, from the approved full renders (read only).
    yue = {}
    for light in ("day", "night"):
        src = RENDERS / f"yue-D-{light}-full/preview.png"
        if not src.is_file():
            continue
        entry = dict(image=deliver(Image.open(src).convert("RGBA"), RUNTIME / "rooms/yue" / light), hotspots={})
        for name in ("desk", "seat", "journal", "mug", "books"):
            rid = f"yue.d.{light}.mask.{name}"
            if rid in recs:
                m = np.asarray(Image.open(recs[rid][0] / "preview.png").convert("L"), dtype=np.float32) / 255
                entry["hotspots"][name] = dict(hit=polygon(m), action={"desk": "learn", "books": "notebook"}.get(name, "inspect"),
                                               alt=ITEMS.get({"seat": "seat"}.get(name, name), (None,) * 6)[5])
        if f"yue.d.{light}.mask.window" in recs:
            entry["window_mask"] = deliver(Image.open(recs[f"yue.d.{light}.mask.window"][0] / "preview.png").convert("L"),
                                           RUNTIME / "fx/yue" / f"window-d-{light}", lossless=True)
        yue[light] = entry
    manifest["rooms"]["yue"] = dict(camera="D", canvas=[1920, 1920], lightings=yue)
    # Scene backgrounds: Yue V (approved renders), Yue P, arrival and the gate.
    story = {}

    def background(key, img, extra=None):
        story[key] = dict(image=deliver(img.convert("RGB"), RUNTIME / "story" / key.replace(".", "/")), **(extra or {}))

    for light in ("day", "night"):
        src = RENDERS / f"yue-V-{light}-full/preview.png"
        if src.is_file():
            background(f"yue.{light}.landscape", flat_on(src))
        if f"yue.p.{light}.full" in recs:
            background(f"yue.{light}.portrait", flat_on(recs[f"yue.p.{light}.full"][0] / "preview.png"))
    for rid in ("story.a01.arrival.v", "story.a01.arrival.p", "story.gate.wide.v", "story.gate.wide.p",
                "story.gate.close.v", "story.gate.close.p", "story.p01.window_memory", "story.a01.gate_photo_plate"):
        if rid in recs:
            background(rid.removeprefix("story."), flat_on(recs[rid][0] / "preview.png"))
    for rid, (folder, r) in recs.items():
        if r["kind"] == "mask" and (rid.startswith("story.") or rid.startswith("yue.p.") or rid.startswith("yue.v.")):
            story.setdefault("masks", {})[rid] = deliver(Image.open(folder / "preview.png").convert("L"),
                                                         RUNTIME / "fx/story" / rid.replace(".", "-"), lossless=True)
    if "story.p01.window_memory" in recs:
        img = flat_on(recs["story.p01.window_memory"][0] / "preview.png")
        story["p01.window_memory"]["thumbnail"] = webp(img.convert("RGB"), RUNTIME / "story/p01/window-memory-thumb", (320, 180))
    manifest["story"] = story
    # Catalogue thumbnails, the key and the map.
    for item in ITEMS:
        rid = f"items.thumb.{item}"
        if rid in recs:
            img = Image.open(recs[rid][0] / "preview.png").convert("RGBA")
            manifest["items"][item] = {f"{s}": webp(img, RUNTIME / "items" / f"{item}-{s}", (s, s)) for s in (128, 256)}
    if "items.studio_key" in recs:
        img = Image.open(recs["items.studio_key"][0] / "preview.png").convert("RGBA")
        manifest["items"]["studio_key"] = {"512": webp(img, RUNTIME / "items/studio-key-512", (512, 512)),
                                           "128": webp(img, RUNTIME / "items/studio-key-128", (128, 128))}
    if "map.hangzhou.blockout" in recs:
        folder, r = recs["map.hangzhou.blockout"]
        img = Image.open(folder / "preview.png").convert("RGBA")
        manifest["map"] = dict(
            images={s: webp(img, RUNTIME / "map" / f"hangzhou-blockout-{s}", (s, s)) for s in (1024, 2048)},
            anchors={k: v["uv"] for k, v in r["slots"].items() if k != "ground"},
            safe_zones=dict(desktop_sidebar=[.72, 0, .28, 1], mobile_sheet=[0, .62, 1, .38]),
            note="Blockout. Replace with the illustrated finish (queue G02.map) keeping these anchors.")
        guides = img.copy()
        from PIL import ImageDraw
        d = ImageDraw.Draw(guides)
        for k, (u, v) in manifest["map"]["anchors"].items():
            x, y = u * img.width, v * img.height
            d.ellipse((x - 14, y - 14, x + 14, y + 14), outline=(200, 40, 40, 255), width=4)
        (BATCH / "runtime").mkdir(exist_ok=True)
        guides.save(BATCH / "runtime/story-map-guides.png")
    manifest["dictionary"] = {k: dict(display=v[0], pinyin=v[1], gloss=v[2], example=v[3], example_en=v[4],
                                      audio=None, review="pending Mandarin reviewer")
                              for k, v in ITEMS.items()}
    (RUNTIME / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    (BATCH / "handoff-private.json").write_text(json.dumps(private, indent=1), encoding="utf-8")
    total = sum(f.stat().st_size for f in RUNTIME.rglob("*") if f.is_file())
    print(f"runtime {total / 1e6:.1f} MB in {sum(1 for _ in RUNTIME.rglob('*.webp'))} files")
    return manifest


def flat_on(path):
    img = Image.open(path).convert("RGBA")
    if img.getchannel("A").getextrema()[0] == 255:
        return img
    bg = Image.new("RGBA", img.size, PAPER + (255,))
    bg.alpha_composite(img)
    return bg


def report(masters):
    """HANDOFF.md: what exists, what was checked, what is still missing."""
    import subprocess
    root = BATCH.parents[2]
    manifest = json.loads((RUNTIME / "manifest.json").read_text(encoding="utf-8"))
    validation = json.loads((BATCH / "validation/report.json").read_text(encoding="utf-8"))
    queue = json.loads((BATCH / "queue/queue.json").read_text(encoding="utf-8"))
    baseline = (BATCH / "renders-baseline.sha256").read_text().split("\n")
    changed = []
    for line in filter(None, baseline):
        digest, name = line.split(maxsplit=1)
        path = RENDERS / name.lstrip("*").removeprefix("./")
        if not path.is_file() or sha(path) != digest:
            changed.append(name)
    sources = json.loads((root / "art/textures/sources.json").read_text(encoding="utf-8"))
    files = sorted(RUNTIME.rglob("*.webp"))
    by_folder = {}
    for f in files:
        key = f.relative_to(RUNTIME).parts[0]
        by_folder[key] = by_folder.get(key, 0) + f.stat().st_size
    layers = manifest["rooms"]["player"]["layers"]
    starter = [l for l in layers if l["lighting"] == "day" and (l["starter"] or l["item"] == "shell")]
    lines = [
        "# Laoshi v2.4 · Blender production hand-off", "",
        f"Generated by `python art/production/produce.py report`. Blender {bpy_version(masters)}, style laoshi-study-v2.", "",
        "## Where things are", "",
        "| What | Path |", "|---|---|",
        "| Masters: PNG, solid masks, records, one scene.blend per group | art/production/v2.4/masters/ (ignored by Git) |",
        "| Runtime WebP and public manifest, staged | art/production/v2.4/runtime/world/v2.4/ |",
        "| Validation composites and report | art/production/v2.4/validation/ |",
        "| Gemini / Nano Banana queue | art/production/v2.4/queue/README.md |",
        "| Development record (inputs, timings, Blender version) | art/production/v2.4/handoff-private.json |",
        "| Recipes | art/blender/recipes/studio.py, yue.py, gate.py, hangzhou_map.py, key.py, thumb.py |", "",
        "The runtime folder is not under web/static. After review, copy it to web/static/world/v2.4/ and add "
        "`/world/` to ART_PATHS in web/src/service-worker.ts with a new art cache name. That is app work and was not done here.", "",
        "## Player studio, camera D", "",
        f"{len(layers)} layers across {', '.join(manifest['rooms']['player']['lightings'])}. Night is rendered as three complete "
        "states (lamp off, lamp lit on the left, lamp lit on the right), so moving the lamp never leaves a light pool behind "
        "and no additive overlay is needed. Every layer blends normally in `order`.", "",
        "| Lighting | Layers |", "|---|---:|"]
    for light in manifest["rooms"]["player"]["lightings"]:
        lines.append(f"| {light} | {sum(l['lighting'] == light for l in layers)} |")
    lines += ["", f"A first-visit room needs {len(starter)} day layers: shell, desk, seat, bed, books and lamp. The starter "
              "fallback is one flat image per lighting.", "",
              "## Validation: layer stacks against full renders", "",
              "Target is mean absolute error below 2.55/255 over the room, on #f3eadb.", "",
              "| Reference | Size | MAE | Alpha MAE | Pixels off by more than 16 | Result |", "|---|---:|---:|---:|---:|---|"]
    for v in validation:
        if "mae" in v:
            lines.append(f"| {v['id']} | {v['size']} | {v['mae']} | {v['alpha_mae']} | {v['share_over_16']:.2%} | {v['status']} |")
        else:
            lines.append(f"| {v['id']} | | | | | {v['status']}: {', '.join(v['missing'])} |")
    lines += ["", "## Download sizes", "", "| Folder | MB |", "|---|---:|"]
    lines += [f"| {k} | {v / 1e6:.2f} |" for k, v in sorted(by_folder.items())]
    lines += [f"| total ({len(files)} files) | {sum(by_folder.values()) / 1e6:.2f} |", "",
              "## Rights", "",
              "All geometry is procedural, written for Laoshi in art/blender. The scroll reuses the shipped "
              "web/static/yue/v1/wall/landscape.webp. Texture maps, luminance and relief only:", ""]
    lines += [f"- {v['title']} by {', '.join(v['creators'])}, {v['license']}, {v['page']}" for v in sources.values()]
    lines += ["", "## Still missing", ""]
    for q in queue:
        lines.append(f"- {q['id']} ({'required' if q['required'] else 'optional'}): {q['state']}")
    lines += ["- Audio, voice, Svelte layouts, icons, animation and device QA belong to the app and content team.",
              "- Mandarin review of the 12 dictionary entries and their example sentences.", "",
              "## Original art", "",
              f"{len(baseline) - 1} files under art/renders were fingerprinted before production. "
              + ("All are unchanged." if not changed else f"Changed: {', '.join(changed)}"), "",
              "## Reproduce from a clean checkout", "", "```powershell",
              "python art/textures/fetch.py", "python art/production/produce.py render",
              "python art/production/produce.py validate", "python art/production/produce.py export",
              "python art/production/queue.py", "python art/production/produce.py report", "```", "",
              "`render` only redoes jobs whose recipe, toolkit, settings or job description changed."]
    (BATCH / "HANDOFF.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-40:]))


def bpy_version(masters):
    for _, r in records(masters):
        return r.get("blender")


# ---------------------------------------------------------------- audit

def decoded(url):
    return Image.open(RUNTIME / url.removeprefix(URL)).convert("RGBA")


def audit(masters):
    """WebP against lossless masters, desktop and mobile comparison sheets, sizes and GPU memory."""
    manifest = json.loads((RUNTIME / "manifest.json").read_text(encoding="utf-8"))
    layers = manifest["rooms"]["player"]["layers"]
    sheets = BATCH / "validation"
    rows = []
    for layer in layers:
        folder = next(masters.glob(f"*/{layer['id']}"))
        master = Image.open(folder / "preview.png").convert("RGBA")
        w, h = master.size
        x, y, cw, ch = layer["crop"]
        box = (round(x * w), round(y * h), round((x + cw) * w), round((y + ch) * h))
        for tier, k in (("desktop", 1), ("mobile", .5)):
            ref = master.crop(box)
            got = decoded(layer["files"][tier]["url"])
            if k != 1:
                ref = ref.resize(got.size, Image.LANCZOS)
            a, b = (np.asarray(i, dtype=np.float32) / 255 for i in (ref.resize(got.size), got))
            pa, pb = a[..., :3] * a[..., 3:], b[..., :3] * b[..., 3:]  # compare what is actually drawn
            err = np.abs(pa - pb) * 255
            mse = float(((pa - pb) ** 2).mean())
            rows.append(dict(id=layer["id"], tier=tier, bytes=layer["files"][tier]["bytes"],
                             mae=round(float(err.mean()), 3), p99=round(float(np.percentile(err, 99)), 1),
                             psnr=round(10 * np.log10(1 / max(mse, 1e-10)), 1),
                             alpha_mae=round(float(np.abs(a[..., 3] - b[..., 3]).mean() * 255), 3)))
    worst = max(rows, key=lambda r: r["mae"])
    # What a visit costs: the files fetched and their decoded size in GPU memory (RGBA, 4 bytes a pixel).
    starter = ["shell", "bed.left", "desk.back_center", "books.right", "seat.desk_front", "lamp.desk_left"]
    dressed = starter + ["renovation_trim", "scroll.wall_back", "rug.center", "tea.desk_right", "plant.floor_right.mature"]
    scenes = {"first visit, day": ("day", starter), "dressed, day": ("day", dressed),
              "first visit, night": ("night_lamp_left", starter)}
    budget = {}
    for label, (light, variants) in scenes.items():
        chosen = [l for l in layers if l["lighting"] == light and l["variant"] in variants]
        for tier, side in (("desktop", 1920), ("mobile", 960)):
            files = [l["files"][tier] for l in chosen]
            budget[f"{label} · {tier}"] = dict(
                layers=len(files), download_kb=round(sum(f["bytes"] for f in files) / 1024),
                gpu_mb=round(sum(f["width"] * f["height"] * 4 for f in files) / 2 ** 20, 1),
                gpu_mb_untrimmed=round(len(files) * side ** 2 * 4 / 2 ** 20, 1))
        # Comparison sheet: the stack from runtime files on both tiers next to the full master render.
        ref_id = {"first visit, day": "player.d.day.full.starter", "dressed, day": "player.d.day.full.dressed",
                  "first visit, night": "player.d.night_lamp_left.full.starter"}[label]
        ref = Image.open(next(masters.glob(f"*/{ref_id}/preview.png"))).convert("RGBA")
        panels = [ref.resize((960, 960), Image.LANCZOS)]
        for tier, size in (("desktop", 1920), ("mobile", 960)):
            canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            for l in sorted(chosen, key=lambda l: l["order"]):
                img = decoded(l["files"][tier]["url"])
                x, y, cw, ch = l["crop"]
                canvas.alpha_composite(img.resize((round(cw * size), round(ch * size))), (round(x * size), round(y * size)))
            panels.append(canvas.resize((960, 960), Image.LANCZOS))
        sheet = Image.new("RGB", (2900, 960), PAPER)
        for k, p in enumerate(panels):
            bg = Image.new("RGBA", p.size, PAPER + (255,))
            bg.alpha_composite(p)
            sheet.paste(bg.convert("RGB"), (k * 970, 0))
        sheet.save(sheets / f"tiers-{label.replace(', ', '-').replace(' ', '_')}.jpg", quality=88)
    report = dict(webp=dict(files=len(rows), mean_mae=round(float(np.mean([r["mae"] for r in rows])), 3),
                            worst=worst, mean_psnr=round(float(np.mean([r["psnr"] for r in rows])), 1),
                            note="premultiplied RGB difference, 0-255, decoded WebP against the PNG master"),
                  budget=budget)
    (sheets / "audit.json").write_text(json.dumps(dict(report, files=rows), indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))
    return report
