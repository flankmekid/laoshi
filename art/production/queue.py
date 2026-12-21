"""Gemini / Nano Banana queue for v2.4: one folder per request with its prompt and references.

python art/production/queue.py      rebuild art/production/v2.4/queue from the table below

Each folder holds prompt.txt, the reference images to attach in the numbered order, and
request.json. A reference that Blender has not rendered yet is listed as blocked instead.
Put the generated image in art/production/v2.4/incoming/ under the output name, never in web/static.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BATCH = ROOT / "art/production/v2.4"
QUEUE, INCOMING = BATCH / "queue", BATCH / "incoming"
YUE = "web/static/yue/v1/"
RUNTIME = "web/static/world/v2.4/"
EXPORTS = "art/production/v2.4/runtime/"

SHEETS = {
    "a": ("neutral", "delighted", "amused"),
    "b": ("surprised", "concerned", "annoyed"),
}
INTRO = {
    "a": "Draw the original adult volunteer described in the attached brief. Use Yue only for framing, "
         "proportions and rendering style. Match fine tapered lines, two-tone fabric shadows and overcast "
         "daylight. Use a waist-up three-quarter pose facing the viewer with one hand on the camera strap. "
         "Use the study and gate for lighting only.",
    "b": "Edit the attached approved sheet A. Use its left portrait as the identity and pose reference "
         "for all three cells. Replace all three expressions. Preserve the exact layout and background.",
}
LAYOUT = ("Return ONE 2304 x 1024 PNG (9:4), one horizontal row of three equal 768 x 1024 cells. "
          "Repeat the SAME volunteer once per cell. Left: {0}. Center: {1}. Right: {2}. "
          "Keep the head, hands and hair inside each cell with clear side margins. Align the bottom-center "
          "pivot, eye line, nose, hair, clothing, straps, hands, scale and lighting identically. "
          "Vary only brows, eyelids, mouth and slight cheek color. No gutters, borders, labels, scenery "
          "or extra figures. Use true transparency or, if unavailable, flat solid magenta (#FF00FF).")
GATE = ("Paint over the attached camera blockout, retaining its architecture, camera, scale and paths. Early autumn in "
        "Hangzhou, a university gate, a plane tree casting dappled light, an understated bakery awning and parked "
        "bicycles. Match the attached study painting's muted plaster, charcoal trim, green-grey leaves, softened "
        "distant buildings and restrained linework. Keep the volunteer's standing area and bottom dialogue area "
        "uncluttered. No people, readable letters, logos, decorative borders or UI.")
MAP = ("Use the attached lake and street blockout as a fixed layout. Render a quiet miniature illustrated Hangzhou "
       "neighborhood in early autumn, with ink-grey roof tiles, warm paper paths, muted jade water and a few "
       "terracotta details. Keep campus, apartment and study on their exact marked centers, but remove guide markers "
       "from final art. Leave generous edges for panning and the lower sheet. No text, pins, portraits or unexplored "
       "landmarks.")
PHOTO = ("Use the attached approved gate plate as the same place at the same time. Create a casual phone photograph "
         "from a student's viewpoint. {version} Match the same railings, trees, light and paving. No visible faces, "
         "lettering, messaging UI or watermark.")
PHOTO_VERSIONS = {
    "lin_haoran": "A slightly out-of-focus thumb crosses the upper gate sign, leaving the gate recognizable.",
    "xu_ning": "The bakery awning is centered with a glimpse of the gate.",
}
BRIEFS = {
    "lin_haoran": ("Lin Haoran 林浩然, 21, male. University exchange-programme volunteer. Short dark hair, a muted "
                   "slate overshirt over a light tee, a compact camera on a rust strap. Easy smile, a little too "
                   "confident with directions. Takes many photos and rarely appears in them. Palette: slate "
                   "#677585, rust #8c5e4d, off-white tee. Keep him clearly distinct from Yue: no glasses, no hair "
                   "ornament, no jade pendant."),
    "xu_ning": ("Xu Ning 徐宁, 21, female. University exchange-programme volunteer and photographer. A dark "
                "chin-length bob, a sage field jacket, a canvas bag and a small camera. Observant, quick to notice "
                "shop signs; collects photos of handwritten signs. Palette: sage #8c9a86, canvas #bda487, charcoal. "
                "Keep her clearly distinct from Yue: no glasses, no hair bun or hairpin, no jade pendant, no wrap top."),
}
# Blender plates the image tool needs, by the export that produces them.
M = "art/production/v2.4/masters/"
PLATES = {
    "gate_close_v": M + "gate.close.v/story.gate.close.v/preview.png",
    "gate_close_p": M + "gate.close.p/story.gate.close.p/preview.png",
    "gate_wide_v": M + "gate.wide.v/story.gate.wide.v/preview.png",
    "gate_wide_p": M + "gate.wide.p/story.gate.wide.p/preview.png",
    "gate_photo": M + "gate.photo/story.a01.gate_photo_plate/preview.png",
    "map": "art/production/v2.4/runtime/story-map-guides.png",
}

def requests():
    out = []
    for who in BRIEFS:
        cast = RUNTIME + f"cast/{who}/"
        for sheet, faces in SHEETS.items():
            refs = ([YUE + "welcome.png", YUE + "listen.png", YUE + "study-landscape.jpg",
                     PLATES["gate_close_v"], f"brief:{who}"] if sheet == "a"
                    else [f"incoming:{who}-sheet-a.png"])
            out.append(dict(
                id=f"G01.{who}.sheet-{sheet}", required=True,
                prompt=INTRO[sheet] + " " + LAYOUT.format(*faces), attach=refs,
                size="2304 x 1024 PNG, 3 columns x 1 row", output=f"{who}-sheet-{sheet}.png",
                destination=cast, cells=[dict(expression=face, crop=[i * 768, 0, 768, 1024],
                    master=f"{who}-{face}.png", destination=cast + face + ".webp")
                    for i, face in enumerate(faces)],
                checks="Left to right: " + ", ".join(faces) + ". Compare scale and line weight with Yue. "
                       "Overlay each cell on sheet A's neutral at 50%. Only facial expression may change. "
                       "Remove any magenta backing before export."))
        out.append(dict(
            id=f"G03.{who}.gate_photo", required=True, prompt=PHOTO.format(version=PHOTO_VERSIONS[who]),
            attach=[PLATES["gate_photo"], PLATES["gate_close_v"]],
            size="1080 × 1920 portrait phone photo, the plate size, plus a 256 × 256 thumbnail cut by the export step",
            output=f"gate-photo-{who}.png", destination=RUNTIME + f"story/a01/gate-photo-{who}.webp",
            checks="Same gate, bakery and railings as the plate. No faces or letters. Gate number area left clear "
                   "for the app overlay."))
    for shot in ("wide", "close"):
        for orient, key in (("landscape", "v"), ("portrait", "p")):
            out.append(dict(
                id=f"G02.gate.{shot}.{orient}", required=False, prompt=GATE,
                attach=[PLATES[f"gate_{shot}_{key}"], YUE + "study-landscape.jpg"],
                size="1920 × 1080" if key == "v" else "1080 × 1920", output=f"gate-{shot}-day-{orient}.png",
                destination=RUNTIME + f"story/gate/{shot}-day-{orient}.webp",
                checks="Only if the Blender plate is rejected. Overlay on the plate: gate piers, kerb lines and the "
                       "bakery awning must register within a few pixels."))
    out.append(dict(
        id="G02.map", required=False, prompt=MAP, attach=[PLATES["map"], YUE + "study-landscape.jpg"],
        size="3072 × 3072 master, exported at 2048 and 1024", output="map-hangzhou.png",
        destination=RUNTIME + "map/hangzhou-2048.webp",
        checks="Landmarks stay on the anchors in map/anchors.json. No labels or pins."))
    return out


def build():
    QUEUE.mkdir(parents=True, exist_ok=True)
    INCOMING.mkdir(parents=True, exist_ok=True)
    table = []
    for req in requests():
        folder = QUEUE / req["id"]
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        (folder / "prompt.txt").write_text(req["prompt"] + "\n", encoding="utf-8")
        attached, blocked = [], []
        for n, ref in enumerate(req["attach"], 1):
            if ref.startswith("brief:"):
                who = ref.split(":")[1]
                name = f"{n}-character-brief-{who}.txt"
                (folder / name).write_text(BRIEFS[who] + "\n", encoding="utf-8")
                attached.append(name)
                continue
            source = INCOMING / ref.split(":")[1] if ref.startswith("incoming:") else ROOT / ref
            if source.is_file():
                name = f"{n}-{source.name}"
                shutil.copy2(source, folder / name)
                attached.append(name)
            else:
                blocked.append(ref)
        state = "blocked" if blocked or req.get("blocked_by") else "ready"
        if (INCOMING / req["output"]).is_file():
            state = "delivered, awaiting review"
        record = dict(req, attach_in_order=attached, missing=blocked, state=state)
        (folder / "request.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        table.append(record)
    (QUEUE / "queue.json").write_text(json.dumps(table, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    lines = ["# v2.4 image-generation queue", "",
             "Rebuilt by `python art/production/queue.py`. Attach the files in each folder in numbered order, paste "
             "prompt.txt, and save the result in `art/production/v2.4/incoming/` under the output name. Never attach "
             "player data. Generated art stays out of web/static until it is reviewed.", "",
             "## Volunteer sheets", "",
             "Generate sheet A for each volunteer. Review it before placing it in incoming, then rerun the "
             "queue command to attach it to that volunteer's sheet B. Keep originals. Split each sheet into "
             "equal thirds using the crop boxes in request.json (x, y, width, height).", "",
             *[f"- Sheet {key.upper()}, left to right — {', '.join(faces)}" for key, faces in SHEETS.items()], "",
             "| ID | Required | State | Output | Destination | Size |", "|---|---|---|---|---|---|"]
    for r in table:
        state = r["state"] + (f" (needs {', '.join(r['missing'])})" if r["missing"] else "") + \
            (f" (after {r['blocked_by']})" if r.get("blocked_by") else "")
        lines.append(f"| {r['id']} | {'yes' if r['required'] else 'optional'} | {state} | {r['output']} | "
                     f"{r['destination']} | {r['size']} |")
    (QUEUE / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(table)} requests, {sum(r['state'] == 'ready' for r in table)} ready")


if __name__ == "__main__":
    build()
