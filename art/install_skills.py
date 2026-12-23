"""Copy repo skill definitions into local discovery folders without overwriting user changes."""
import argparse
import hashlib
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("target", choices=["claude","agents","all"], default="all", nargs="?")
args = parser.parse_args()
root = Path(__file__).resolve().parent
for target in (["claude","agents"] if args.target=="all" else [args.target]):
    for name in ("laoshi-room","laoshi-object","laoshi-art"):
        relative = Path("skills")/name/"SKILL.md"
        source = (root/relative).read_text(encoding="utf-8")
        assert source.startswith("---\nname: "+name+"\ndescription: ") and "\n---\n" in source[4:]
        dest = root.parent/("."+target)/relative
        if dest.exists():
            current = dest.read_text(encoding="utf-8")
            # Upgrade only known, unmodified releases.
            previous = {
                "laoshi-room": {
                    "2808cf263257c6aa3ee4499583f0b7c60057342777c22209b882aee96f5dc4ed",
                    "096082beed21ab3c7d21f7781eef29548d2941afd05774e790f3037fcf5031bc",
                    "1819ab82db3d939bc58cda6d72d6bf4468b07f16d0cf733a9f8fadc908325ce5",
                },
                "laoshi-object": {
                    "8ad0e77b6821ceBba3029e3d455c4037969b11fa54d71e0479148c7b9c4422a0".lower(),
                    "fc812312019aeb414f92b512aa2fb9fc819db082e989817a87e7bafbc67e07aa",
                },
            }
            if hashlib.sha256(current.encode()).hexdigest() in previous.get(name,()):
                dest.write_text(source, encoding="utf-8", newline="\n")
            elif current != source:
                raise SystemExit(f"Review existing changes before updating {dest}")
        else:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("x",encoding="utf-8",newline="\n") as out:
                out.write(source)
        print(dest)
