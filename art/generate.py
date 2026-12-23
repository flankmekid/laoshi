"""Generate a batch of pictures with Anima through a local ComfyUI.

    python art/generate.py art-inbox/batches/NAME

Reads jobs.json from the batch folder and writes returns/JOB-SEED.png. Pictures that already exist are skipped.
Start ComfyUI first: see "Local generation" in art/skills/laoshi-art/SKILL.md.

    {"size": [1344, 768], "seeds": [1, 2], "negative": "...", "jobs": {"plain": "prompt", "mahoyo": "prompt"}}

A job can follow the lines of an existing picture, which fixes the pose and layout and leaves the style to the prompt.
Lower "change" to keep more of its colours. 1 ignores them.
The picture is scaled to fit the batch size, so give both the same shape:

    "jobs": {"think": {"prompt": "...", "guide": "web/static/yue/v1/think.png", "change": 0.8}}

"lora": {"name": "yue.safetensors", "strength": 0.8} beside "size" uses something art/train.py taught Anima.

"rest" beside "size" is how many seconds the graphics card idles after each picture, which keeps long batches cooler.

"contrast": true finds the lines in a dark Blender render, which gives a room correct furniture and perspective.

"erase" lists areas whose lines Anima should not follow, measured in the finished picture, such as an eyebrow drawn
over a fringe: "erase": [[LEFT, TOP, RIGHT, BOTTOM]]

    python art/generate.py PICTURE.png --redraw LEFT TOP RIGHT BOTTOM --prompt "what belongs there"

Redraws one area at full size and saves three tries beside the picture as PICTURE-fix1.png and so on.

    python art/generate.py PICTURE.png --restore LEFT TOP RIGHT BOTTOM --guide ORIGINAL.png

Puts one small item back from the picture that was followed and saves PICTURE-restored.png.

    python art/generate.py PICTURE.png --comb X Y X Y ...

Removes a thin line drawn across hair, such as an eyebrow over a fringe. Give points along the line from left to right.
Saves PICTURE-combed.png.
"""
import argparse
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SERVER = "http://127.0.0.1:8188"
NEGATIVE = "worst quality, low quality, blurry, jpeg artifacts, artist name, signature, watermark, text"


def call(path, body=None, kind="application/json"):
    data = json.dumps(body).encode() if isinstance(body, dict) else body
    request = urllib.request.Request(SERVER + path, data, {"Content-Type": kind})
    with urllib.request.urlopen(request) as response:
        return response.read()


def node(kind, **inputs):
    return {"class_type": kind, "inputs": inputs}


def workflow(prompt, negative, size, seed):
    return {
        "model": node("UNETLoader", unet_name="anima-aesthetic-v1.1.safetensors", weight_dtype="default"),
        "clip": node("CLIPLoader", clip_name="qwen_3_06b_base.safetensors", type="stable_diffusion"),
        "vae": node("VAELoader", vae_name="qwen_image_vae.safetensors"),
        "yes": node("CLIPTextEncode", text=prompt, clip=["clip", 0]),
        "no": node("CLIPTextEncode", text=negative, clip=["clip", 0]),
        "blank": node("EmptyLatentImage", width=size[0], height=size[1], batch_size=1),
        "sample": node("KSampler", model=["model", 0], positive=["yes", 0], negative=["no", 0], latent_image=["blank", 0],
                       seed=seed, steps=36, cfg=4.5, sampler_name="er_sde", scheduler="simple", denoise=1.0),
        "decode": node("VAEDecode", samples=["sample", 0], vae=["vae", 0]),
        "save": node("SaveImage", images=["decode", 0], filename_prefix="laoshi"),
    }


def generate(graph, front=False):
    ticket = json.loads(call("/prompt", {"prompt": graph, "front": front}))["prompt_id"]
    while not (history := json.loads(call(f"/history/{ticket}"))):
        time.sleep(1)
    result = history[ticket]
    if result["status"]["status_str"] != "success":
        raise SystemExit(json.dumps(result["status"]["messages"][-1], indent=1))
    return call("/view?" + urllib.parse.urlencode(result["outputs"]["save"]["images"][0]))


def flat(path, size):
    """A transparent picture on the plain grey that sprites are cut out from later."""
    picture = Image.open(path).convert("RGBA")
    page = Image.new("RGBA", picture.size, (200, 200, 200))
    page.alpha_composite(picture)
    return page.convert("RGB").resize(size, Image.LANCZOS)


def outline(picture, contrast=False):
    """White lines on black, without old shadow edges or hair shine, which Anima would draw again."""
    grey = np.array(picture.convert("L"))
    if contrast:
        grey = cv2.createCLAHE(6, (8, 8)).apply(grey)
    grey = grey.astype(np.float32)
    lines = cv2.GaussianBlur(grey, (0, 0), 2.4) - cv2.GaussianBlur(grey, (0, 0), 0.8)
    lines = np.clip((lines - 4) * 14, 0, 255).astype(np.uint8)
    _, labels, stats, _ = cv2.connectedComponentsWithStats((lines > 40).astype(np.uint8), connectivity=8)
    longest = np.maximum(stats[:, cv2.CC_STAT_WIDTH], stats[:, cv2.CC_STAT_HEIGHT])
    strength = np.bincount(labels.ravel(), lines.ravel()) / stats[:, cv2.CC_STAT_AREA]
    lines[~((strength > 120) & (longest > 9))[labels]] = 0
    return Image.fromarray(lines).convert("RGB")


def follow(graph, job, size):
    picture = flat(job["guide"], size)
    lines = outline(picture, job.get("contrast", False))
    for box in job.get("erase", []):
        lines.paste(0, box)
    graph["guide"] = node("LoadImage", image=upload(lines))
    graph["patch"] = node("ModelPatchLoader", name="anima-lllite-any-test-like-v2.safetensors")
    graph["follow"] = node("AnimaLLLiteApply", model=["model", 0], model_patch=["patch", 0], image=["guide", 0],
                           strength=job.get("strength", 0.8), start_percent=0.0, end_percent=job.get("until", 0.8))
    graph["source"] = node("LoadImage", image=upload(picture))
    graph["blank"] = node("VAEEncode", pixels=["source", 0], vae=["vae", 0])
    graph["sample"]["inputs"] |= {"model": ["follow", 0], "denoise": job.get("change", 0.8)}


def upload(image):
    data = io.BytesIO()
    image.save(data, "PNG")
    body = (b'--cut\r\nContent-Disposition: form-data; name="image"; filename="redraw.png"\r\n'
            b"Content-Type: image/png\r\n\r\n" + data.getvalue() + b"\r\n--cut--\r\n")
    return json.loads(call("/upload/image", body, "multipart/form-data; boundary=cut"))["name"]


def redraw(path, box, prompt, strength, tries):
    """Work on an enlarged square around the area, so a small hand gets a whole picture's worth of detail."""
    picture = Image.open(path).convert("RGB")
    left, top, right, bottom = box
    side = min(max(right - left, bottom - top) * 2, *picture.size)
    x = min(max((left + right - side) // 2, 0), picture.width - side)
    y = min(max((top + bottom - side) // 2, 0), picture.height - side)
    square = (x, y, x + side, y + side)
    mask = Image.new("L", picture.size)
    ImageDraw.Draw(mask).rectangle(box, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(side / 40))
    name = upload(picture.crop(square).resize((1024, 1024), Image.LANCZOS))
    for attempt in range(1, tries + 1):
        graph = workflow(prompt, NEGATIVE + ", bad hands, extra fingers, missing fingers", (1024, 1024), attempt)
        graph["source"] = node("LoadImage", image=name)
        graph["blank"] = node("VAEEncode", pixels=["source", 0], vae=["vae", 0])
        graph["sample"]["inputs"]["denoise"] = strength
        patch = Image.open(io.BytesIO(generate(graph, front=True))).convert("RGB").resize((side, side), Image.LANCZOS)
        fixed = picture.copy()
        fixed.paste(patch, square[:2], mask.crop(square))
        fixed.save(path.with_stem(f"{path.stem}-fix{attempt}"))


def restore(path, box, guide):
    picture = Image.open(path).convert("RGB")
    left, top, right, bottom = box
    item = np.array(flat(guide, picture.size).crop(box))
    centre = ((left + right) // 2, (top + bottom) // 2)
    blended = cv2.seamlessClone(item, np.array(picture), np.full(item.shape[:2], 255, np.uint8), centre, cv2.NORMAL_CLONE)
    Image.fromarray(blended).save(path.with_stem(f"{path.stem}-restored"))


def comb(path, points, reach=2.6):
    """Carry the hair just above the line down to the hair just below it, which keeps every strand whole."""
    picture = np.array(Image.open(path).convert("RGB")).astype(np.float32)
    combed = picture.copy()
    xs, ys = points[::2], points[1::2]
    for x in range(xs[0], xs[-1] + 1):
        middle = np.interp(x, xs, ys)
        ends = np.float32([middle - reach, middle + reach])
        above, below = cv2.remap(picture, np.float32([x, x]), ends, cv2.INTER_LINEAR).reshape(2, 3)
        for y in range(int(np.ceil(ends[0])), int(ends[1]) + 1):
            combed[y, x] = above + (below - above) * (y - ends[0]) / (2 * reach)
    Image.fromarray(combed.round().astype(np.uint8)).save(path.with_stem(f"{path.stem}-combed"))


def batch(folder):
    spec = json.loads((folder / "jobs.json").read_text(encoding="utf-8"))
    returns = folder / "returns"
    returns.mkdir(exist_ok=True)
    for seed in spec["seeds"]:
        for name, job in spec["jobs"].items():
            path = returns / f"{name}-{seed}.png"
            if path.exists():
                continue
            start = time.time()
            job = {"prompt": job} if isinstance(job, str) else job
            graph = workflow(job["prompt"], spec.get("negative", NEGATIVE), spec["size"], seed)
            if lora := spec.get("lora"):
                graph["plain"] = graph["model"]
                graph["model"] = node("LoraLoaderModelOnly", model=["plain", 0], lora_name=lora["name"],
                                      strength_model=lora["strength"])
            if "guide" in job:
                follow(graph, job, spec["size"])
            path.write_bytes(generate(graph))
            print(f"{path.name}  {time.time() - start:.0f}s", flush=True)
            time.sleep(spec.get("rest", 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", type=Path, help="batch folder, or the picture to redraw")
    parser.add_argument("--redraw", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--restore", type=int, nargs=4, metavar=("LEFT", "TOP", "RIGHT", "BOTTOM"))
    parser.add_argument("--comb", type=int, nargs="+", metavar="X Y")
    parser.add_argument("--guide", type=Path)
    parser.add_argument("--prompt")
    parser.add_argument("--strength", type=float, default=0.6, help="0 keeps the area, 1 ignores it")
    parser.add_argument("--tries", type=int, default=3)
    args = parser.parse_args()
    if args.redraw:
        redraw(args.path, args.redraw, args.prompt, args.strength, args.tries)
    elif args.restore:
        restore(args.path, args.restore, args.guide)
    elif args.comb:
        comb(args.path, args.comb)
    else:
        batch(args.path)
