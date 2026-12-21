"""Experimental batch: catalogue items, atmospheres and animation masks for the player's studio and
Yue's study. Not approved for v2.4. Masters go to art/production/experimental/, never v2.4/.

python art/production/produce.py --batch experimental plan | render [--proof] | validate | export
"""
import json
from pathlib import Path

import produce
from produce import HOST, LIGHTS, ORDER, STARTER, YUE, full, lamp, mask, scene

ART = Path(__file__).resolve().parents[1]
BATCH_DIR = ART / "production/experimental"
CATALOG = json.loads((ART / "blender/extra/catalog.json").read_text(encoding="utf-8"))
# The starter piece an item takes the place of, by category. Lamps replace the lamp in their socket.
REPLACES = {"desk": "desk.back_center", "seat": "seat.desk_front", "bed": "bed.left"}
AFTER = {"desk": "desk.back_center", "seat": "seat.desk_front", "bed": "bed.left", "rug": "rug.center",
         "plant": "plant.{socket}.droop", "lamp": "lamp.{socket}", "decor": "tea.{socket}",
         "scroll": "scroll.{socket}", "curtain": "renovation_trim"}
ATMOSPHERES = ["clear_day", "clear_night", "overcast_morning", "sunset", "rain_afternoon", "rain_night", "autumn",
               "winter", "spring"]
NIGHT_ATMOSPHERES = {"clear_night", "rain_night"}


def sections():
    """Every catalogue placement, as (section, item, category, socket)."""
    for item, spec in CATALOG.items():
        for socket in spec["sockets"]:
            yield f"{item}.{socket}", item, spec["category"], socket


def order():
    """The release order, with each catalogue placement drawn right after the piece it stands in for."""
    out = list(ORDER)
    for name, _, category, socket in sections():
        at = out.index(AFTER[category].format(socket=socket)) + 1
        while at < len(out) and out[at].split(".")[0] in CATALOG:
            at += 1
        out.insert(at, name)
    return out


ORDER_X = order()
HOST_X = dict(HOST, **{name: "desk.back_center" for name, _, category, _ in sections() if category in ("lamp", "decor")})


def replaced(category, socket):
    if category == "lamp":
        return f"lamp.{socket}"
    return REPLACES.get(category)


def catalog_groups():
    groups = []
    idx = ORDER_X.index
    for light, state in LIGHTS.items():
        on = lamp(state) or "lamp.desk_left"
        outputs = []
        for name, item, category, socket in sections():
            base = STARTER + [on]
            swap = replaced(category, socket)
            if swap in base:
                base = [name if s == swap else s for s in base]
            hosted = [k for k, v in HOST_X.items() if v == (swap or name)]
            context = [s for s in base if s != name and s not in hosted and (name in base or idx(s) < idx(name))]
            earlier = [s for s in context if s != "shell" and idx(s) < idx(name)]
            lit = name if swap and swap == lamp(state) else lamp(state)
            glow = (["shell"] + ([lit] if state["lamp"] else [])) if state["night"] else day_glow([name])
            receivers = ["shell"] + ([HOST_X[name]] if name in HOST_X else [])
            outputs.append(dict(id=f"player.d.{light}.{name}", kind="layer", layer=name, receivers=receivers,
                                context=context, earlier=earlier, glow=glow, order=idx(name),
                                **({} if name in base else {"tint": True})))
        if state["lamp"] and state["night"]:  # what each catalogue lamp throws into the starter room
            for name, _, category, socket in sections():
                if category == "lamp" and socket == state["lamp"]:
                    outputs.append(full(f"player.d.{light}.full.light.{name}", sorted(STARTER + [name], key=idx),
                                        glow=["shell", name]))
        for label, swaps, extra in SHOWCASES:
            shown = [swaps.get(s, s) for s in STARTER + [on]] + [e for e in extra if e != swaps.get(on)]
            lit = swaps.get(on, on)
            glow = (["shell"] + ([lit] if state["lamp"] else [])) if state["night"] else day_glow(shown)
            outputs.append(dict(id=f"player.d.{light}.full.{label}", kind="full", reference=True,
                                shown=sorted(set(shown), key=idx), glow=glow))
        groups.append(dict(name=f"catalog.player.d.{light}", asset="studio_plus", view="D", night=state["night"],
                           outputs=outputs))
    return groups


def day_glow(shown):
    """By day the release lamps' shades stay in place to shape the light, as in the release set.
    A catalogue lamp's shade and bulb join only when it is shown: its glowing paper would warm the
    room for every other piece."""
    return ORDER + [s for s in shown if s.split(".")[0] in CATALOG and CATALOG[s.split(".")[0]]["category"] == "lamp"]


SHOWCASES = [  # (label, starter swaps, extra items) rendered whole to validate the layer stacks
    ("showcase_a", {"desk.back_center": "desk_traditional.back_center", "seat.desk_front": "chair_wooden.desk_front",
                    "bed.left": "bed_navy.left"},
     ["rug_patterned.center", "bamboo.floor_left", "vase.desk_right", "calligraphy.wall_back", "curtain.window"]),
    ("showcase_b", {"desk.back_center": "desk_minimal.back_center", "seat.desk_front": "chair_upholstered.desk_front",
                    "bed.left": "bed_cream.left", "lamp.desk_left": "lantern.desk_left",
                    "lamp.desk_right": "lamp_modern.desk_right"},
     ["rug_woven.center", "pothos.floor_right", "textbooks.desk_right", "lamp_modern.desk_right", "curtain.window"]),
]

PLAYER_ROOM = STARTER + ["lamp.desk_left"]


def atmosphere_groups():
    groups = []
    for atm in ATMOSPHERES:
        night = atm in NIGHT_ATMOSPHERES
        sets = [f"atmosphere={atm}"]
        glow = ["shell", "lamp.desk_left"] if night else None
        player = [full(f"atmo.player.{atm}.full", PLAYER_ROOM, **({"glow": glow} if glow else {})),
                  dict(id=f"atmo.player.{atm}.shell", kind="layer", layer="shell", receivers=[],
                       **({"glow": ["shell"]} if night else {}))]
        yue = [full(f"atmo.yue.{atm}.full", YUE), dict(id=f"atmo.yue.{atm}.shell", kind="layer", layer="shell",
                                                        receivers=[])]
        if atm == "clear_day":
            player.append(mask("atmo.player.mask.window", ["shell"], opening=True))
            yue.append(mask("atmo.yue.mask.window", ["shell"], opening=True))
        groups.append(scene(f"atmo.player.{atm}", "studio_plus", "D", player, night, sets))
        groups.append(scene(f"atmo.yue.{atm}", "yue_plus", "D", yue, night, sets))
    return groups


def animation_groups():
    plants = [s for s in ORDER_X if s.startswith("plant.")] + [n for n, _, c, _ in sections() if c == "plant"]
    lamps = [s for s in ORDER_X if s.startswith("lamp.")] + [n for n, _, c, _ in sections() if c == "lamp"]
    out = [mask("anim.player.mask.foliage", ["shell"], objects=["Plane tree leaves", "Trees"]),
           mask("anim.player.mask.curtain", ["shell", "curtain.window"], sections=["curtain.window"]),
           mask("anim.player.anchors", ["shell"] + ANCHORS)]
    out += [mask(f"anim.player.mask.leaves.{p}", ["shell", p], objects=["Leaf", "Petiole", "Vine"]) for p in plants]
    out += [mask(f"anim.player.mask.shade.{l}", ["shell", "desk.back_center", l], objects=["Shade", "Cone shade"]) for l in lamps]  # the modern lamp's lit inside faces away
    yue = [mask("anim.yue.mask.foliage", ["shell"], objects=["Plane tree leaves", "Trees"]),
           mask("anim.yue.anchors", ["shell"] + YUE_ANCHORS)]
    return [scene("anim.player.d", "studio_plus", "D", out), scene("anim.yue.d", "yue_plus", "D", yue)]


ANCHORS = [f"anchor.steam.tea.{s}.{p}" for s in ("desk_left", "desk_right") for p in ("spout", "lid")] + [
    f"anchor.glow.lamp.{s}" for s in ("desk_left", "desk_right")] + [
    f"anchor.sway.plant.{s}.{p}" for s in ("floor_right", "floor_left") for p in ("pivot", "crown")] + [
    f"anchor.curtain.{p}.{s}" for p in ("rod", "hem") for s in ("left", "right")] + [
    f"anchor.window.{k}" for k in range(4)] + [f"anchor.dust.floor.{k}" for k in range(4)]
YUE_ANCHORS = ["anchor.steam.mug"] + [f"anchor.window.{k}" for k in range(4)] + [f"anchor.dust.floor.{k}" for k in range(4)]


def thumb_groups():
    return [scene(f"thumb.{item}", "catalog_thumb", "D", [full(f"items.thumb.{item}", ["item"])],
                  sets=[f"item={item}"], size=512) for item in CATALOG]


def groups():
    return catalog_groups() + atmosphere_groups() + animation_groups() + thumb_groups() + environment_groups()


ENVIRONMENTS = {  # scene: (sections, camera shots)
    "grandma": (["court", "house", "garden_wall", "plants", "table", "backdrop"], ["wide", "table", "moon_gate"]),
    "teahouse": (["room", "counter", "tables", "lanterns"], ["wide", "counter", "table"]),
    "lakeside": (["path", "rail", "furniture", "water", "willows", "pavilion", "distance"], ["wide", "bench", "pavilion"]),
    "cafe": (["room", "counter", "tables", "lamps"], ["wide", "counter", "window"]),
    "bar": (["room", "bar", "stage", "lamps"], ["wide", "stage", "counter"]),
}


def environment_groups():
    """Reference sets for painted backgrounds: a proof render, depth and an object map per shot.

    Proof quality only (render them with --proof) until the paintover workflow is approved.
    """
    groups = []
    for name, (shown, shots) in ENVIRONMENTS.items():
        for shot in shots:
            for view in ("V", "P"):
                key = f"env.{name}.{shot}.{view.lower()}"
                groups.append(scene(key, f"env_{name}", view, [
                    full(key, shown, proof=True),
                    mask(f"{key}.depth", shown, depth=True),
                    mask(f"{key}.objects", shown, segments=[s for s in shown if s != "backdrop"])],
                    name == "bar", [f"shot={shot}"], size=1280 if view == "V" else 720))
    return groups


def sources(asset):
    """Hash of everything one recipe reads: the toolkit, the recipes it runs and the extra modules it imports."""
    import re
    recipes, files, seen = [asset], [], set()
    while recipes:
        name = recipes.pop()
        if name in seen:
            continue
        seen.add(name)
        path = ART / "blender/recipes" / f"{name}.py"
        text = path.read_text(encoding="utf-8")
        files.append(path)
        recipes += re.findall(r'"recipes/(\w+)\.py"', text)
        for line in re.findall(r"^from extra import (.+)$", text, re.M):
            files += [ART / "blender/extra" / f"{m.strip()}.py" for m in line.split(",")]
    if ART / "blender/extra/catalog.py" in files:
        files += [ART / "blender/extra/catalog.json"] + sorted((ART / "production/experimental/textures").glob("*.png"))
    files = sorted((ART / "blender").glob("*.py")) + sorted(set(files)) + [
        ART / "blender/extra/__init__.py", ART / "textures/sources.json", ART / "style/palette.json"]
    return produce.digest(*(f.read_bytes() for f in files))


# ---------------------------------------------------------------- finishing

def roots(masters):
    """Experimental masters and the v2.4 masters of the same size, which hold the starter layers."""
    release = ART / "production/v2.4" / ("proofs/masters" if "proofs" in masters.parts else "masters")
    return [masters, release]


def layer_index(masters):
    import finish
    found = {}
    for root in roots(masters):
        for folder, r in finish.records(root):
            if r["kind"] == "layer" and r["id"].startswith("player.d."):
                found.setdefault(r["id"], (folder, r))
    return found


def stack(index, light, shown):
    import finish
    layers = [index.get(f"player.d.{light}.{s}") for s in shown]
    if None in layers:
        return None, [s for s, l in zip(shown, layers) if l is None]
    out = None
    for folder, _ in sorted(layers, key=lambda l: ORDER_X.index(l[1]["layer"])):
        img = finish.load(folder / "preview.png")
        out = img if out is None else finish.over(out, img)
    return out, []


def solve_overlay(base, target, room, soften=2.):
    """The least-opaque colour layer that turns `base` into `target` under normal blending.

    Both are straight RGB in 0..1 on the same background. Where the target is lighter the layer
    leans to white, where darker to black, so one layer can carry a whole change of light. Alpha is
    softened a little to keep render noise out, then the colour is solved again for that alpha.
    """
    import cv2
    import numpy as np
    up = np.where(target > base, (target - base) / np.maximum(1 - base, 1e-4), 0)
    down = np.where(target < base, (base - target) / np.maximum(base, 1e-4), 0)
    alpha = np.clip(np.maximum(up, down).max(-1), 0, 1) * room
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), soften)
    a = np.maximum(alpha, 1e-4)[..., None]
    colour = np.clip((target - base * (1 - a)) / a, 0, 1)
    return np.concatenate([colour, alpha[..., None]], -1)


def overlay_error(base, target, overlay, room):
    import numpy as np
    a = overlay[..., 3:]
    result = overlay[..., :3] * a + base * (1 - a)
    return float((np.abs(result - target) * 255)[room > .5].mean())


def validate(masters):
    import numpy as np
    import finish
    index = layer_index(masters)
    report, lights = [], {}
    for folder, rec in finish.records(masters):
        if not rec.get("reference"):
            continue
        light = rec["id"].split(".")[2]
        stacked, missing = stack(index, light, rec["shown"])
        if missing:
            report.append(dict(id=rec["id"], status="missing layers", missing=missing))
            continue
        ref = finish.load(folder / "preview.png")
        room = ref[..., 3] > .5
        swapped = [g for g in rec.get("glow", ()) if g.split(".")[0] in CATALOG]
        if swapped:
            if (light, swapped[0]) not in lights:
                lights[light, swapped[0]] = lamp_light(masters, index, light, swapped[0])
            if lit := lights[light, swapped[0]]:
                stacked = finish.over(stacked, lit["overlay"])
        diff = np.abs(finish.on(finish.PAPER, stacked) - finish.on(finish.PAPER, ref)) * 255
        mae = float(diff[room].mean())
        report.append(dict(id=rec["id"], mae=round(mae, 3), size=rec["size"],
                           status="pass" if mae < 2.55 else "fail"))
    for (light, name), lit in lights.items():
        if lit:
            report.append(dict(id=f"lamp_light.{light}.{name}", overlay_mae=round(lit["error"], 3),
                               status="pass" if lit["error"] < 2.55 else "fail"))
    for room_name in ("player", "yue"):
        for atm in ATMOSPHERES[1:]:
            pieces = atmosphere(masters, room_name, atm)
            if pieces:
                report.append(dict(id=f"atmo.{room_name}.{atm}", overlay_mae=round(pieces["error"], 3),
                                   overlay_cover=round(pieces["cover"], 3),
                                   status="pass" if pieces["error"] < 2.55 else "fail"))
    out = BATCH_DIR / "validation"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for r in report:
        print(r)
    return report



def atmosphere(masters, room_name, atm):
    """Window plate and light overlay for one atmosphere, from that room's clear-day render."""
    import numpy as np
    import finish

    def get(rid):
        path = next(masters.glob(f"*/{rid}/preview.png"), None)
        return finish.load(path) if path else None
    base, target = get(f"atmo.{room_name}.clear_day.full"), get(f"atmo.{room_name}.{atm}.full")
    shell, window = get(f"atmo.{room_name}.{atm}.shell"), get(f"atmo.{room_name}.mask.window")
    if base is None or target is None or shell is None or window is None:
        return None
    win = window[..., 0]
    plate = np.concatenate([shell[..., :3], win[..., None]], -1)
    with_plate = finish.over(base, plate)
    room = (target[..., 3] > .5).astype(np.float32)
    b, t = finish.on(finish.PAPER, with_plate), finish.on(finish.PAPER, target)
    overlay = solve_overlay(b, t, room)
    return dict(plate=plate, overlay=overlay, full=target, error=overlay_error(b, t, overlay, room),
                cover=float(overlay[..., 3][room > .5].mean()))


def lamp_light(masters, index, light, name):
    """Overlay from the standard lamp's light to a catalogue lamp's, solved on the starter room.

    Swapping a lamp changes how the whole room is lit, which the layers (all lit by the standard
    lamp) cannot carry. Drawn last, over every layer, while that lamp is lit.
    """
    import finish
    path = next(masters.glob(f"*/player.d.{light}.full.light.{name}/preview.png"), None)
    base, _ = stack(index, light, sorted(STARTER + [name], key=ORDER_X.index))
    if path is None or base is None:
        return None
    target = finish.load(path)
    room = (target[..., 3] > .5).astype("float32")
    b, t = finish.on(finish.PAPER, base), finish.on(finish.PAPER, target)
    overlay = solve_overlay(b, t, room)
    return dict(overlay=overlay, error=overlay_error(b, t, overlay, room))


def sprites(dest):
    """Small textures the runtime animates: steam, rain, dust and a glass glint. Drawn, not rendered."""
    import numpy as np
    from PIL import Image, ImageFilter
    r = np.random.default_rng(7)
    dest.mkdir(parents=True, exist_ok=True)
    y, x = np.mgrid[0:256, 0:96] / np.array([256, 96])[:, None, None]
    wisp = np.exp(-((x - .5 - .12 * np.sin(y * 9)) / (.1 + .25 * (1 - y))) ** 2) * np.clip(y * 1.4, 0, 1) * (1 - y) ** .5
    steam = Image.fromarray(np.uint8(np.dstack([np.full_like(wisp, 255)] * 3 + [np.clip(wisp * 170, 0, 255)])))
    streaks = np.zeros((512, 512), np.float32)
    for _ in range(140):
        cx, cy, length = r.integers(0, 512), r.integers(0, 512), r.integers(18, 60)
        for k in range(length):
            yy, xx = (cy + k) % 512, (cx + k // 6) % 512
            streaks[yy, xx] = max(streaks[yy, xx], .55 * (k / length))
    rain = Image.fromarray(np.uint8(streaks * 255)).filter(ImageFilter.GaussianBlur(.6))
    rain = Image.merge("RGBA", [Image.new("L", rain.size, 225)] * 3 + [rain])
    yy, xx = np.mgrid[-16:16, -16:16] / 16
    mote = np.exp(-(xx ** 2 + yy ** 2) * 4)
    dust = Image.fromarray(np.uint8(np.dstack([np.full_like(mote, 255)] * 3 + [mote * 200])))
    g = np.mgrid[0:128, 0:512][1] / 512
    band = np.exp(-((g - .5) / .08) ** 2) * .5
    glint = Image.fromarray(np.uint8(np.dstack([np.full_like(band, 255)] * 3 + [band * 255])))
    out = {}
    for name, img in (("steam", steam), ("rain_streaks", rain), ("dust_mote", dust), ("glass_glint", glint)):
        img.save(dest / f"{name}.png")
        out[name] = img
    return out


def crop(img):
    """Trim transparent margins of a float RGBA or grey array. Returns the PIL image and its rect."""
    import numpy as np
    from PIL import Image
    alpha = img[..., 3] if img.ndim == 3 else img
    ys, xs = np.nonzero(alpha > 1 / 255)
    h, w = alpha.shape
    if not len(xs):
        x0, y0, x1, y1 = 0, 0, 1, 1
    else:
        x0, y0, x1, y1 = max(0, xs.min() - 2), max(0, ys.min() - 2), min(w, xs.max() + 3), min(h, ys.max() + 3)
    part = np.clip(img[y0:y1, x0:x1] * 255, 0, 255).astype(np.uint8)
    pil = Image.fromarray(part, "RGBA" if img.ndim == 3 else "L")
    return pil, [round(x0 / w, 5), round(y0 / h, 5), round((x1 - x0) / w, 5), round((y1 - y0) / h, 5)]


def export(masters):
    """Stage experimental runtime files and a manifest under experimental/runtime, never web/static."""
    import shutil
    import numpy as np
    from PIL import Image
    import finish
    runtime = BATCH_DIR / "runtime/world/x"
    shutil.rmtree(runtime, ignore_errors=True)
    finish.RUNTIME, finish.URL = runtime, "/world/x/"
    manifest = dict(version="x-1", status="experimental, not approved", blend="normal straight alpha",
                    catalog={}, atmospheres={}, lamp_switch={}, lamp_light={}, animation={})
    records = {r["id"]: (f, r) for f, r in finish.records(masters)}
    for name, item, category, socket in sections():
        entry = manifest["catalog"].setdefault(item, dict(category=category, sockets=CATALOG[item]["sockets"],
                                                          replaces=REPLACES.get(category) or (
                                                              "lamp.{socket}" if category == "lamp" else None),
                                                          host=HOST_X.get(name, "shell"), layers={}))
        for light in LIGHTS:
            rid = f"player.d.{light}.{name}"
            if rid not in records:
                continue
            folder, r = records[rid]
            img, rect, canvas = finish.crop_layer(folder / "preview.png")
            solid = np.asarray(Image.open(folder / "solid.png").convert("L"), dtype=np.float32) / 255
            entry["layers"].setdefault(socket, {})[light] = dict(
                id=rid, order=r["order"], canvas=list(canvas), crop=rect, hit=finish.polygon(solid),
                files=finish.deliver(img, runtime / "rooms/player" / light / name.replace(".", "-")))
        thumb = records.get(f"items.thumb.{item}")
        if thumb:
            img = Image.open(thumb[0] / "preview.png").convert("RGBA")
            entry["thumbnail"] = {str(s): finish.webp(img, runtime / "items" / f"{item}-{s}", (s, s)) for s in (128, 256)}
    for room_name in ("player", "yue"):
        for atm in ATMOSPHERES[1:]:
            pieces = atmosphere(masters, room_name, atm)
            if not pieces:
                continue
            base = runtime / "atmospheres" / room_name / atm
            plate, plate_rect = crop(pieces["plate"])
            overlay = pieces["overlay"]
            ov = Image.fromarray(np.clip(overlay * 255, 0, 255).astype(np.uint8), "RGBA")
            full = Image.fromarray(np.clip(finish.on(finish.PAPER, pieces["full"]) * 255, 0, 255).astype(np.uint8))
            manifest["atmospheres"].setdefault(room_name, {})[atm] = dict(
                window_plate=dict(crop=plate_rect, files=finish.deliver(plate, base.with_name(f"{atm}-window"))),
                light_overlay=dict(draw="last, over every layer", files=finish.deliver(ov, base.with_name(f"{atm}-light"))),
                fallback=finish.deliver(full, base.with_name(f"{atm}-full")),
                overlay_mae=round(pieces["error"], 3), night=atm in NIGHT_ATMOSPHERES)
    index = layer_index(masters)
    for socket in ("desk_left", "desk_right"):
        lit = "night_lamp_left" if socket == "desk_left" else "night_lamp_right"
        shown = STARTER + [f"lamp.{socket}"]
        off, _ = stack(index, "night_off", shown)
        on, _ = stack(index, lit, shown)
        if off is None or on is None:
            continue
        room = (on[..., 3] > .5).astype(np.float32)
        b, t = finish.on(finish.PAPER, off), finish.on(finish.PAPER, on)
        overlay = solve_overlay(b, t, room)
        ov = Image.fromarray(np.clip(overlay * 255, 0, 255).astype(np.uint8), "RGBA")
        manifest["lamp_switch"][socket] = dict(
            note="Draw over the night_off stack and fade from 0 to 1 to switch the lamp on.",
            mae=round(overlay_error(b, t, overlay, room), 3),
            files=finish.deliver(ov, runtime / "fx/player" / f"lamp-on-{socket}"))
    for light, state in LIGHTS.items():
        for name, _, category, socket in sections():
            if not (state["night"] and category == "lamp" and socket == state["lamp"]):
                continue
            lit = lamp_light(masters, index, light, name)
            if lit:
                ov = Image.fromarray(np.clip(lit["overlay"] * 255, 0, 255).astype(np.uint8), "RGBA")
                manifest["lamp_light"][name] = dict(
                    note=f"Draw last, over every layer, while this lamp is lit ({light}).", mae=round(lit["error"], 3),
                    files=finish.deliver(ov, runtime / "fx/player" / f"light-{name.replace('.', '-')}"))
    for rid, (folder, r) in records.items():
        if not rid.startswith("anim."):
            continue
        if rid.endswith(".anchors"):
            manifest["animation"].setdefault(rid.split(".")[1], {})["anchors"] = {
                k.removeprefix("anchor."): v["uv"] for k, v in r["slots"].items() if k.startswith("anchor.")}
            continue
        m = np.asarray(Image.open(folder / "preview.png").convert("L"), dtype=np.float32) / 255
        img, rect = crop(m)
        manifest["animation"].setdefault(rid.split(".")[1], {}).setdefault("masks", {})[rid] = dict(
            crop=rect, files=finish.deliver(img, runtime / "fx/masks" / rid.replace(".", "-"), lossless=True))
    for name, img in sprites(BATCH_DIR / "sprites").items():
        manifest["animation"].setdefault("sprites", {})[name] = finish.webp(img, runtime / "fx/sprites" / name)
    (runtime / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    total = sum(f.stat().st_size for f in runtime.rglob("*.webp"))
    print(f"experimental runtime {total / 1e6:.1f} MB in {sum(1 for _ in runtime.rglob('*.webp'))} files")
