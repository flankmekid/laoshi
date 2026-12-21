"""Headless scene builder. Run through run.py from any working directory."""
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402

import furniture  # noqa: E402
import geo  # noqa: E402
import light  # noqa: E402
import props  # noqa: E402
import rooms  # noqa: E402
import stage  # noqa: E402
import style  # noqa: E402

builders = {}
# Recipes see every helper by name, so a short file is enough to add an asset.
toolkit = {"bpy": bpy, "light": light, "builders": builders}
for module in (stage, style, geo, rooms, furniture, props):
    toolkit.update({k: v for k, v in vars(module).items() if not k.startswith("_")})

device = stage.setup_render()
asset = stage.opts.asset
recipe = Path(__file__).parent / "recipes" / f"{asset}.py"
if not recipe.is_file():
    sys.exit(f"No recipe at {recipe}")
exec(compile(recipe.read_text(encoding="utf-8"), str(recipe), "exec"), toolkit)
builders[asset]()
if not stage.scene.world:
    light.still_life()
light.settle()
stage.finish(device)
