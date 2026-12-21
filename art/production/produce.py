"""Laoshi v2.4 production batch: plan, render, validate and export, resuming where it stopped.

python art/production/produce.py plan               list every job and whether it is current
python art/production/produce.py render [GLOB ...]  render jobs whose inputs changed, optionally only some
python art/production/produce.py validate           stack layers against references, write the report
python art/production/produce.py export             WebP, thumbnails, hit areas and the runtime manifest
python art/production/produce.py restamp [GLOB ...] accept a toolkit change after proving it leaves outputs alone

Masters go to art/production/v2.4/masters/GROUP/ID. A group is one Blender process, so one scene
build, one lighting state and one camera. art/renders is never written.
"""
from fnmatch import fnmatch
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ART = HERE.parent
BATCH = HERE / "v2.4"
MASTERS = BATCH / "masters"
BLENDER = os.getenv("BLENDER_BIN") or r"E:\SteamLibrary\steamapps\common\Blender\blender.exe"
FINAL = dict(size=1920, samples=512)

# Draw order, back to front. The same order decides which items count as earlier context.
ORDER = ["shell", "renovation_trim", "scroll.wall_back", "scroll.wall_left", "rug.center", "bed.left",
         "desk.back_center", "lamp.desk_left", "lamp.desk_right", "tea.desk_left", "tea.desk_right", "books.right",
         "seat.desk_front"] + [f"plant.{s}.{g}" for s in ("floor_left", "floor_right")
                               for g in ("young", "growing", "mature", "droop")]
HOST = {"lamp.desk_left": "desk.back_center", "lamp.desk_right": "desk.back_center",
        "tea.desk_left": "desk.back_center", "tea.desk_right": "desk.back_center"}
STARTER = ["shell", "bed.left", "desk.back_center", "books.right", "seat.desk_front"]
DRESSED = ["renovation_trim", "scroll.wall_back", "rug.center", "tea.desk_right", "plant.floor_right.mature"]
ALTERNATE = ["scroll.wall_left", "rug.center", "tea.desk_left", "plant.floor_left.young"]
# Night has three states: lamp off, or lit in one of its two sockets.
LIGHTS = {
    "day": dict(night=False, lamp="desk_left"),
    "night_off": dict(night=True, lamp=None),
    "night_lamp_left": dict(night=True, lamp="desk_left"),
    "night_lamp_right": dict(night=True, lamp="desk_right"),
}


def ordered(names):
    return sorted(set(names), key=ORDER.index)


def lamp(state):
    return f"lamp.{state['lamp']}" if state["lamp"] else None


def conflicts(section, state):
    """Tea and a lit lamp cannot share a socket, so that pairing is never rendered."""
    return bool(state["lamp"]) and section.startswith("tea.") and section.endswith(state["lamp"]) and state["night"]


def studio_groups():
    groups = []
    for light, state in LIGHTS.items():
        on = lamp(state) or "lamp.desk_left"
        base = STARTER + [on]
        glow = ["shell"] + ([lamp(state)] if state["lamp"] else []) if state["night"] else ORDER
        outputs = []
        for name in ORDER:
            if conflicts(name, state) or (state["lamp"] and state["night"] and name.startswith("lamp.") and name != on):
                continue
            hosted = [k for k, v in HOST.items() if v == name]
            # A later starter's shadow is cut out over every starter before it, so a starter is lit
            # with all of them present. Over an optional piece the shadow is drawn instead.
            context = [s for s in base if s != name and s not in hosted
                       and (name in base or ORDER.index(s) < ORDER.index(name))]
            earlier = [s for s in context if s != "shell" and ORDER.index(s) < ORDER.index(name)]
            receivers = [] if name == "shell" else ["shell"] + ([HOST[name]] if name in HOST else [])
            job = dict(id=f"player.d.{light}.{name}", kind="layer", layer=name, receivers=receivers,
                       context=[] if name == "shell" else context, earlier=earlier, glow=glow,
                       order=ORDER.index(name))
            if name == "renovation_trim":
                job["holdout"] = ["shell"]
            if name not in base and name != "shell":  # optional pieces keep the colour of what they reflect
                job["tint"] = True
            outputs.append(job)
        if light == "night_off":
            outputs.append(dict(id=f"player.d.{light}.full.starter", kind="full", shown=ordered(base), glow=glow,
                                reference=True))
        if light in ("day", "night_lamp_left"):
            for label, extra in (("starter", []), ("dressed", DRESSED)):
                outputs.append(dict(id=f"player.d.{light}.full.{label}", kind="full",
                                    shown=ordered(base + extra), glow=glow, reference=True))
        if light in ("day", "night_lamp_right"):
            shown = ordered(STARTER + ["lamp.desk_right"] + ALTERNATE)
            if light == "night_lamp_right":
                shown = [s for s in shown if not conflicts(s, state)]
            outputs.append(dict(id=f"player.d.{light}.full.alternate", kind="full", shown=shown, glow=glow,
                                reference=True, proof=True))
        outputs.append(dict(id=f"player.d.{light}.mask.window", kind="mask", shown=ORDER,
                            white=dict(opening=True)))
        groups.append(dict(name=f"player.d.{light}", asset="studio", view="D", night=state["night"],
                           outputs=outputs))
    return groups


def scene(name, asset, view, outputs, night=False, sets=(), size=None):
    for out in outputs:
        out.setdefault("size", size)
        if out["size"] is None:
            del out["size"]
    return dict(name=name, asset=asset, view=view, night=night, sets=list(sets), outputs=outputs)


def full(id, shown=None, **extra):
    return dict(id=id, kind="full", shown=shown, **extra)


def mask(id, shown=None, **white):
    return dict(id=id, kind="mask", shown=shown, white=white)


YUE = ["shell", "desk", "seat", "journal", "mug", "books"]
PLAYER_STARTER = STARTER + ["lamp.desk_left"]
GATE = ["street", "gate", "wall", "bakery", "bicycles", "trees"]
THUMBS = ["desk", "seat", "bed", "books", "lamp", "rug", "scroll", "plant", "tea", "renovation_trim"]


def story_groups():
    groups = []
    for light in ("day", "night"):
        night = light == "night"
        groups.append(scene(f"yue.p.{light}", "yue", "P", night=night, size=1080, outputs=[
            full(f"yue.p.{light}.full", YUE),
            mask(f"yue.p.{light}.mask.window", YUE, opening=True),
            mask(f"yue.p.{light}.mask.furniture", YUE, sections=["desk", "seat", "journal", "mug", "books"])]))
        groups.append(scene(f"yue.v.{light}", "yue", "V", night=night, size=1920, outputs=[
            mask(f"yue.v.{light}.mask.window", YUE, opening=True),
            mask(f"yue.v.{light}.mask.foliage", YUE, objects=["Plane tree leaves", "Trees"]),
            mask(f"yue.v.{light}.mask.furniture", YUE, sections=["desk", "seat", "journal", "mug", "books"])]))
        groups.append(scene(f"yue.d.{light}", "yue", "D", night=night, size=1920, outputs=[
            mask(f"yue.d.{light}.mask.window", YUE, opening=True)] + [
            mask(f"yue.d.{light}.mask.{s}", YUE, sections=[s]) for s in YUE[1:]]))
    groups.append(scene("yue.window", "yue", "V", sets=["shot=window"], size=1920, outputs=[
        full("story.p01.window_memory", YUE)]))
    for view, size in (("V", 1920), ("P", 1080)):
        v = view.lower()
        groups.append(scene(f"player.{v}.arrival", "studio", view, size=size, outputs=[
            full(f"story.a01.arrival.{v}", PLAYER_STARTER),
            mask(f"story.a01.arrival.{v}.mask.window", PLAYER_STARTER, opening=True),
            mask(f"story.a01.arrival.{v}.mask.furniture", PLAYER_STARTER, sections=STARTER[1:] + ["lamp.desk_left"])]))
        for shot in ("wide", "close"):
            groups.append(scene(f"gate.{shot}.{v}", "gate", view, sets=[f"shot={shot}"], size=size, outputs=[
                full(f"story.gate.{shot}.{v}", GATE),
                mask(f"story.gate.{shot}.{v}.mask.foliage", GATE, objects=["Plane tree leaves"]),
                mask(f"story.gate.{shot}.{v}.mask.foreground", GATE, sections=["bicycles"])]))
    groups.append(scene("gate.photo", "gate", "P", sets=["shot=photo"], size=1080, outputs=[
        full("story.a01.gate_photo_plate", GATE)]))
    groups.append(scene("map", "hangzhou_map", "A", size=2048, outputs=[
        full("map.hangzhou.blockout", ["ground", "campus", "studio", "yue_study", "unknown"])]))
    groups.append(scene("key", "key", "D", size=1024, outputs=[full("items.studio_key", ["item"])]))
    for item in THUMBS:
        groups.append(scene(f"thumb.{item}", "thumb", "D", sets=[f"item={item}"], size=512, outputs=[
            full(f"items.thumb.{item}", ["item"])]))
    return groups


def all_groups():
    return studio_groups() + story_groups()


def digest(*parts):
    h = hashlib.sha256()
    for part in parts:
        h.update(part if isinstance(part, bytes) else json.dumps(part, sort_keys=True).encode())
    return h.hexdigest()[:16]


def source_hash(asset):
    if BATCH.name == "experimental":
        import experimental
        return experimental.sources(asset)
    files = sorted((ART / "blender").glob("*.py")) + [ART / "blender/recipes" / f"{asset}.py",
                                                       ART / "textures/sources.json", ART / "style/palette.json"]
    return digest(*(f.read_bytes() for f in files))


def plan(size, samples):
    jobs = []
    for group in GROUPS():
        source = source_hash(group["asset"])
        for out in group["outputs"]:
            res = dict(size=out.get("size", min(960, size) if out.get("proof") else size), samples=samples)
            key = digest(source, group["asset"], group["view"], group["night"], group.get("sets", []), out, res)
            done = MASTERS / group["name"] / out["id"] / "record.json"
            current = done.is_file() and json.loads(done.read_text(encoding="utf-8")).get("inputs") == key
            jobs.append(dict(group=group, out=dict(out, inputs=key, source=source), res=res, current=current))
    return jobs


def render(patterns, size, samples):
    pending = [j for j in plan(size, samples) if not j["current"]
               and (not patterns or any(fnmatch(j["out"]["id"], p) for p in patterns))]
    batches = {}
    for job in pending:
        batches.setdefault((job["group"]["name"], job["res"]["size"], job["res"]["samples"]), []).append(job)
    for (name, size, samples), jobs in batches.items():
        group = jobs[0]["group"]
        root = MASTERS / name
        root.mkdir(parents=True, exist_ok=True)
        spec = root / f"jobs-{size}.json"
        spec.write_text(json.dumps([j["out"] for j in jobs], indent=1), encoding="utf-8")
        args = [group["asset"], str(root), "--view", group["view"], "--size", str(size), "--samples", str(samples),
                "--jobs", str(spec)] + (["--night"] if group["night"] else [])
        for pair in group.get("sets", []):
            args += ["--set", pair]
        print(f"{name}: {len(jobs)} outputs at {size}px", flush=True)
        subprocess.run([BLENDER, "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
                        "--python", str(ART / "blender/build.py"), "--", *args], check=True,
                       stdout=subprocess.DEVNULL if "-q" in sys.argv else None)


def restamp(patterns):
    """Carry finished outputs across a toolkit change that leaves them as they were.

    For each stale final whose proof was made from the same sources, render that proof again with
    the current toolkit and compare. Only if every re-rendered proof in a group matches the old one
    does the group's records take the new inputs, with a note of the source they were rendered from.
    """
    global MASTERS
    final_root, proof_root, check = MASTERS, BATCH / "proofs" / "masters", BATCH / "proofs" / "check"
    finals = {j["out"]["id"]: j for j in plan(**FINAL) if not j["current"]
              and (not patterns or any(fnmatch(j["out"]["id"], p) for p in patterns))}
    proofs = {j["out"]["id"]: j for j in plan(size=640, samples=48)}
    groups = {}
    for rid, job in finals.items():
        rec_path = final_root / job["group"]["name"] / rid / "record.json"
        old = proof_root / job["group"]["name"] / rid / "record.json"
        if not rec_path.is_file() or not old.is_file():
            continue
        rec = json.loads(rec_path.read_text())
        if rec["source"] != json.loads(old.read_text())["source"]:
            continue
        if any(rec.get(k) != v for k, v in job["out"].items() if k not in ("inputs", "source")):
            continue  # the job itself changed, so the output must be rendered again
        groups.setdefault(job["group"]["name"], []).append(rid)
    MASTERS = check
    render([i for ids in groups.values() for i in ids], size=640, samples=48)
    MASTERS = final_root
    import numpy as np
    from PIL import Image
    for name, ids in groups.items():
        kept = []
        for i in ids:
            worst = float(np.abs(np.asarray(Image.open(check / name / i / "preview.png"), dtype=np.float32)
                                 - np.asarray(Image.open(proof_root / name / i / "preview.png"), dtype=np.float32)).max())
            if worst > 2:
                print(f"{i}: changed by up to {worst:.0f}/255, render it again")
                continue
            kept.append(i)
            for root, job in ((final_root, finals[i]), (proof_root, proofs[i])):
                path = root / name / i / "record.json"
                rec = json.loads(path.read_text(encoding="utf-8"))
                rec["restamped"] = dict(rendered_from=rec["source"], verified=f"proof re-render within {worst:.0f}/255")
                rec["inputs"], rec["source"] = job["out"]["inputs"], job["out"]["source"]
                path.write_text(json.dumps(rec, indent=1), encoding="utf-8")
        print(f"{name}: {len(kept)} of {len(ids)} outputs unchanged, records updated")


GROUPS = all_groups

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-q"]
    if "--batch" in args:  # experimental work renders apart from the release
        at = args.index("--batch")
        name = args.pop(at + 1)
        args.pop(at)
        import experimental
        import finish
        assert name == "experimental", name
        BATCH = finish.BATCH = HERE / name
        MASTERS = BATCH / "masters"
        GROUPS = experimental.groups
    command, *rest = args or ["plan"]
    res = dict(FINAL)
    if "--proof" in rest:  # quick look at every job: small, few samples, separate folder
        rest.remove("--proof")
        MASTERS = BATCH / "proofs" / "masters"
        res = dict(size=640, samples=48)
    if command == "plan":
        for job in plan(**res):
            print("current" if job["current"] else "pending", job["group"]["name"], job["out"]["id"])
    elif command == "render":
        render(rest, **res)
    elif command == "restamp":
        restamp(rest)
    else:
        import finish
        module = experimental if BATCH.name == "experimental" else finish
        getattr(module, command)(MASTERS)
