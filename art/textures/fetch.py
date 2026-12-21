"""Download the CC0 texture maps listed in sources.json and verify their checksums.

python art/textures/fetch.py            fetch anything missing
python art/textures/fetch.py --add ID   look up a Poly Haven texture and record it first
"""
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
manifest = here / "sources.json"
MAPS = {"diff": "Diffuse", "nor": "nor_gl", "rough": "Rough"}


def get(url):
    with urlopen(Request(url, headers={"User-Agent": "texture-fetch/1.0"})) as reply:
        return reply.read()


def describe(asset):
    info = json.loads(get(f"https://api.polyhaven.com/info/{asset}"))
    files = json.loads(get(f"https://api.polyhaven.com/files/{asset}"))
    return {
        "title": info["name"],
        "creators": list(info["authors"]),
        "page": f"https://polyhaven.com/a/{asset}",
        "license": "CC0-1.0",
        "license_url": "https://polyhaven.com/license",
        "modifications": "Luminance and relief only. Recoloured to the Laoshi palette at render time.",
        "width_m": round(info["dimensions"][0] / 1000, 3),
        "files": {key: {"url": files[name]["2k"]["jpg"]["url"], "md5": files[name]["2k"]["jpg"]["md5"]}
                  for key, name in MAPS.items()},
    }


sources = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
if "--add" in sys.argv:
    for asset in sys.argv[sys.argv.index("--add") + 1:]:
        sources[asset] = describe(asset)
    manifest.write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")
for asset, meta in sources.items():
    for key, file in meta["files"].items():
        dest = here / f"{asset}_{key}.jpg"
        if not dest.is_file():
            data = get(file["url"])
            if hashlib.md5(data).hexdigest() != file["md5"]:
                sys.exit(f"Checksum mismatch for {dest.name}")
            dest.write_bytes(data)
        print(dest.name)
