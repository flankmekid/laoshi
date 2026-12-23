import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.services.studio import GOODS, SLOTS, STARTER, give, owned, put, store


def room(**extra):
    return {"layout": STARTER.copy(), **extra}


def test_styles_replace_each_other():
    state = room()
    put(state, "bed_navy")
    assert state["layout"]["bed"] == "left" and state["styles"] == {"bed": "bed_navy"}
    put(state, "bed")
    assert state["styles"] == {} and state["layout"] == STARTER


def test_the_desk_holds_the_lamp_and_one_more_thing():
    state = room()
    put(state, "vase")
    assert state["layout"]["decor"] == "desk_right"
    put(state, "lantern", "desk_right")
    assert (state["layout"]["lamp"], state["layout"]["decor"]) == ("desk_right", "desk_left")
    put(state, "tea")
    assert state["layout"]["tea"] == "desk_left"
    assert "decor" not in state["layout"] and "decor" not in state["styles"]


def test_furniture_stays_and_slots_are_checked():
    state = room()
    store(state, "lamp")
    for change in (lambda: store(state, "desk"), lambda: put(state, "rug", "desk_left")):
        with pytest.raises(HTTPException):
            change()
    assert "lamp" not in state["layout"]


def test_story_gifts_reach_older_saves_and_never_push_things_out():
    state = room(done=["p01", "a01", "a02"], keepsakes=["celadon"])
    assert {"photo_frame", "curtain", "tea"} <= owned(state)
    assert "lantern" not in owned(state)
    give(state, "a02")
    assert state["layout"]["curtain"] == "window"
    put(state, "tea")
    give(state, "w04")
    assert "decor" not in state["layout"]


def test_everything_for_sale_has_been_drawn():
    lib = Path(__file__).parents[2] / "web/src/lib"
    styles = json.loads((lib / "room-preview.json").read_text(encoding="utf-8"))["catalog"]
    base = json.loads((lib / "room-art.json").read_text(encoding="utf-8"))["layers"]
    for item, (place, _) in GOODS.items():
        drawn = {layer["socket"] or "trim" for layer in base if layer["item"] == item}
        assert set(SLOTS[place]) <= (set(styles[item]["layers"]) if item in styles else drawn), item
    assert set(styles) <= set(GOODS)
