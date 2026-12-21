"""Launch a clean Blender process for each variant."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
exe = os.getenv("BLENDER_BIN") or shutil.which("blender")
if not exe:
    exe = r"E:\SteamLibrary\steamapps\common\Blender\blender.exe"
if not Path(exe).is_file():
    sys.exit("Set BLENDER_BIN to the full path of the Blender executable.")
if len(sys.argv)<2:
    sys.exit("Usage: python art/blender/run.py player [--view D] [--night] [--layer desk]")
asset, *opts = sys.argv[1:]
if not asset.isidentifier():
    sys.exit("Use an asset identifier")
def option(key, default):
    return opts[opts.index(key)+1] if key in opts else default
batch, variant = option("--batch",None), option("--variant",None)
for key in ("--batch","--variant"):
    if key in opts:
        del opts[opts.index(key):opts.index(key)+2]
tag = "-".join([asset,option("--view","D"),"night" if "--night" in opts else "day",
                option("--layer","full")]+([variant] if variant else []))
if not tag.replace("-","_").isidentifier():
    sys.exit("Invalid variant")
if batch and not all(c.isalnum() or c in "._-" for c in batch):
    sys.exit("Invalid batch name")
# A batch keeps its proofs away from the final renders.
dest = here.parent/"production"/batch/"proofs"/tag if batch else here.parent/"renders"/tag
dest.mkdir(parents=True,exist_ok=True)
subprocess.run([exe,"-b","--factory-startup","--disable-autoexec","--python-exit-code","1",
                "--python",str(here/"build.py"),"--",asset,str(dest),*opts],check=True)
print(dest)
