"""Experimental: Yue's study with an atmosphere (--set atmosphere=...) and animation anchors."""
import stage as _stage
from extra import weather

exec(compile((Path(_stage.__file__).parent / "recipes/yue.py").read_text(encoding="utf-8"), "yue.py", "exec"))


def yue_plus():
    weather.prepare(choices.get("atmosphere"))
    study()
    weather.finish(choices.get("atmosphere"), _stage.opening)
    section("anchor.steam.mug", (-1.72, -.52 + (-.45 if opts.view == "P" else 0), .8 + .11), "fx")
    o = _stage.opening
    up = Vector((0, 0, 1))
    for k, (s, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        section(f"anchor.window.{k}", tuple(o.centre + o.along * s * o.width / 2 + up * v * o.height / 2), "fx")
    toward = o.inward + o.along * .42 - Vector((0, 0, .62))
    for k, (s, v) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        p = o.centre + o.along * s * o.width / 2 + up * v * o.height / 2
        section(f"anchor.dust.floor.{k}", tuple(p + toward * (p.z / -toward.z)), "fx")


builders["yue_plus"] = yue_plus
