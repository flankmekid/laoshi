"""Apply a reviewed Python edit to a copy of an existing .blend in background mode."""
import sys
from pathlib import Path
import bpy

recipe, output = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--")+1:])
source = Path(bpy.data.filepath)
if not source.is_file() or output.exists() or output.suffix != ".blend":
    raise ValueError("Open an existing scene and choose a new .blend output path.")
exec(compile(recipe.read_text(encoding="utf-8"), str(recipe), "exec"),
     {"bpy":bpy, "scene":bpy.context.scene})
bpy.ops.wm.save_as_mainfile(filepath=str(output),copy=True,compress=True)
