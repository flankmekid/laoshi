"""Verify generated artifacts and check shared framing for isolated room layers."""
from pathlib import Path
import json
import struct
import sys

root = Path(__file__).resolve().parents[1]
def check(folder):
    meta = json.loads((folder/"manifest.json").read_text())
    assert (folder/"scene.blend").stat().st_size > 1000
    data = (folder/"preview.png").read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n") and data[25] == 6 and data[-8:-4] == b"IEND"
    assert struct.unpack(">II",data[16:24]) == (meta["size"], meta.get("height", meta["size"]))
    assert meta["slots"] and (meta["scale"] is None or meta["scale"] > 0)
    for slot in meta["slots"].values():
        assert slot["meshes"] > 0 and (meta["view"] in "VP" or all(0 <= p <= 1 for p in slot["uv"]))
    if meta["layer"]:
        assert meta["layer"] in meta["slots"]
        full = folder.with_name(folder.name.rsplit("-",1)[0]+"-full")/"manifest.json"
        ref = json.loads(full.read_text())
        for key in ["size","scale","slots","view","asset","night"]:
            assert ref[key] == meta[key], (key,folder)
    print("OK",folder.name)


if __name__ == "__main__":
    folders = [root/"renders"/p for p in sys.argv[1:]] or [
        p.parent for p in (root/"renders").glob("*/manifest.json")]
    if not folders:
        sys.exit("Render an asset first")
    for folder in folders:
        check(folder)
