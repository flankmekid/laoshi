"""Teach Anima a character or style from approved pictures, through the same local ComfyUI as generate.py.

    python art/train.py art-inbox/approved/NAME --steps 800

The folder holds pictures, each with a caption of the same name: wave.png and wave.txt. Use pictures that Anima drew
itself and that passed review. Leave Gemini pictures out: Google's terms don't allow training on them.
The result is saved as NAME.safetensors for "lora" in jobs.json. Training the same name again needs --replace.
"""
import argparse
import json
import shutil
import time
from pathlib import Path

from generate import call, node, workflow

COMFY = Path("E:/ComfyUI/ComfyUI_windows_portable/ComfyUI")


def train(folder, steps, rate, rank, replace):
    pictures = sorted(folder.glob("*.png"))
    missing = [picture.name for picture in pictures if not picture.with_suffix(".txt").exists()]
    if not pictures or missing:
        raise SystemExit(f"{folder}: {len(pictures)} pictures, without a caption: {missing}")
    saved = COMFY / "models/loras" / f"{folder.name}.safetensors"
    if saved.exists() and not replace:
        raise SystemExit(f"{saved} exists")
    data = f"train-{folder.name}-{int(time.time())}"
    shutil.copytree(folder, COMFY / "input" / data)

    parts = workflow("", "", (64, 64), 0)
    graph = {key: parts[key] for key in ("model", "clip", "vae")} | {
        "pictures": node("LoadImageTextDataSetFromFolder", folder=data),
        "data": node("MakeTrainingDataset", images=["pictures", 0], texts=["pictures", 1], vae=["vae", 0], clip=["clip", 0]),
        "train": node("TrainLoraNode", model=["model", 0], latents=["data", 0], positive=["data", 1], batch_size=1,
                      grad_accumulation_steps=1, steps=steps, learning_rate=rate, rank=rank, optimizer="AdamW",
                      loss_function="MSE", seed=0, training_dtype="bf16", lora_dtype="fp32", quantized_backward=False,
                      algorithm="LoRA", gradient_checkpointing=True, checkpoint_depth=1, offloading=False,
                      existing_lora="[None]", bucket_mode=False, bypass_mode=False),
        "save": node("SaveLoRA", lora=["train", 0], prefix=f"loras/{data}"),
    }
    ticket = json.loads(call("/prompt", {"prompt": graph}))["prompt_id"]
    start = time.time()
    while not (history := json.loads(call(f"/history/{ticket}"))):
        time.sleep(5)
    result = history[ticket]
    if result["status"]["status_str"] != "success":
        raise SystemExit(json.dumps(result["status"]["messages"][-1], indent=1))
    file = result["outputs"]["save"]["files"][0]
    shutil.copy(COMFY / "output" / file["subfolder"] / file["filename"], saved)
    print(f"{saved.name}  {len(pictures)} pictures  {steps} steps  {time.time() - start:.0f}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--steps", type=int, default=800)
    parser.add_argument("--rate", type=float, default=1e-4)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    train(args.folder, args.steps, args.rate, args.rank, args.replace)
