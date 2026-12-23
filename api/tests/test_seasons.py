from copy import deepcopy
from itertools import product
import re

import pytest
from fastapi import HTTPException

from app.services import seasons
from app.services.exchange import CAST, STARTER, chapter, gates, run_script


def said(block):
    return " ".join(part if isinstance(part, str) else part[2] for beat in block["beats"] for part in beat["text"])


def play(state, key, branch, selections=None):
    chapter(state, "start", key, -1)
    run = state["runs"][key]
    path = {}
    while key in state["runs"]:
        nodes = run_script(key, state, run)
        node = run["node"]
        assert node not in path
        line = path[node] = nodes[node]
        assert line["beats"] and all(beat["text"] for beat in line["beats"])
        for part in (part for beat in line["beats"] for part in beat["text"]):
            assert part
            if not isinstance(part, str):
                # Erhua attaches to the preceding syllable in 这儿 and 哪儿.
                spoken = re.sub("([这哪])儿", r"\1", part[0])
                assert len(re.findall(r"[\u3400-\u9fff]", spoken)) == len(part[1].split()), part
        assert all(target in nodes for _, target in line["choices"])
        if len(path) == 4:
            snapshot = deepcopy(state)
            chapter(state, "start", key, -1)
            assert state == snapshot
        count = len(line["choices"])
        chapter(state, "advance", key, (selections or {}).get(node, max(0, count-1) if branch else 0))
    return path


@pytest.mark.parametrize("pair,branch", list(product(CAST, (0, 1))))
def test_seasons(pair, branch):
    state = dict(done=["p01", "a01"], cast=CAST[pair], layout=STARTER.copy(),
                 question=["food", "lake"][branch], gate_choice=["find", "wait"][branch])
    state["layout"]["rug"] = "center"
    for op in ("quiz", "answer", "start", "advance"):
        with pytest.raises(HTTPException):
            chapter(state, op, "w06", 0)
    for key in seasons.TITLES:
        assert next(c for c in gates(state, set(), set()) if not c["complete"])["id"] == key
        path = play(state, key, branch)
        assert len(path) >= 50 and "end" in path
        if key == "a02":
            assert "07 16" in path["bag"]["card"]
        if key == "w02":
            assert ("saxophone" in said(path["test"])) == bool(branch)
            assert ("signal_test" in path) == ("carry" in state["story_choices"]["a04"])
        if key == "w06":
            assert ("bench" in said(path["start"])) == bool(branch)
            assert ("print shop" in said(path["gate"])) == bool(branch)
        original = deepcopy(state)
        play(state, key, 1-branch)
        assert state == original
    assert len(state["done"]) == 13 and state["layout"]["rug"] == "center"
    for job in (0, 1, 2, 1):
        play(state, "visit", 0, {"job": job})
    assert state["keepsakes"].count("celadon") == 1
    assert set(state["visits"]) == seasons.JOBS


def test_dinner_gift_and_private_draft():
    state = {"unlocked": ["p01", "a01"], "profile": {"pair": "fm"}}
    for key in ("p01", "a01", *seasons.TITLES):
        path = play(state, key, 0, {"message": 1} if key == "w03" else {})
        if key == "a05":
            play(state, "visit", 0, {"job": 1})
            assert state["visits"] == ["plants", "tea"]
        if key == "w03":
            assert "draft" in path and "sent" not in path
            assert "shelf" in said(path["home"])
        if key == "w05":
            assert "parcel" in path and "note" in path
            assert state["keepsakes"].count("celadon") == 1
    assert "parcel" not in play(state, "visit", 0)
    assert state["done"] == ["p01", "a01", *seasons.TITLES]


def test_plain_bowls_and_lid_at_the_show():
    state = dict(done=["p01", "a01"], cast=CAST["ff"], question="food")
    for key in seasons.TITLES:
        path = play(state, key, 0, {"garnish": 1, "job": 2})
        if key == "a04":
            assert "crossed" in path and "plain_order_ok" in path
        if key == "a05":
            assert state["visits"] == ["meal"]
        if key == "w02":
            assert "crossed-out onion" in said(path["signal_test"])
            return
    pytest.fail("Show was never reached")
