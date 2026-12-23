from copy import deepcopy
from datetime import date
from itertools import product

import pytest

from fastapi import HTTPException

from app.services.exchange import CAST, STARTER, chapter, public_state, run_script
from app.services.scene import parse, proceeds


def said(block):
    return " ".join(part if isinstance(part, str) else part[2] for beat in block["beats"] for part in beat["text"])


def mandarin(block):
    return [part for beat in block["beats"] for part in beat["text"] if not isinstance(part, str)]


def play(state, key, selections):
    chapter(state, "start", key, -1)
    run = state["runs"][key]
    prior = len(run["history"])
    path = {}
    while key in state["runs"]:
        node = run["node"]
        assert node not in path
        line = run_script(key, state, run)[node]
        assert line["beats"] and all(beat["text"] for beat in line["beats"])
        path[node] = line
        if len(path) % 8 == 1:
            view = public_state(state, [], 1, 0, date(2026, 9, 1))
            blocks = view["runs"][key]["blocks"]
            assert blocks[0] == line
            assert all(map(proceeds, blocks[:-1])) and not proceeds(blocks[-1])
            assert len(view["runs"][key]["history"]) == prior + len(path)-1
            saved = deepcopy(state)
            chapter(state, "start", key, -1)
            assert saved == state
        chapter(state, "advance", key, selections.get(node, 0))
    return path


@pytest.mark.parametrize("pair,food,find,quiet", list(product(CAST, range(2), range(2), range(2))))
def test_launch_routes(pair, food, find, quiet):
    state = {"unlocked": ["p01", "a01"], "profile": {"pair": pair}}
    prologue = play(state, "p01", {"goal": 4, "notes": quiet, "feedback": 1, "window": food,
                                   "call": 1, "first": 1, "second": 1})
    assert {"slow", "north", "sea", "view"} <= prologue.keys()
    assert ("feedback" in prologue) == bool(quiet)
    assert state["study_goal"] == "curious"
    assert state["disclosure"] == ("quiet" if quiet else "tell")
    assert state["question"] == ("food" if food else "lake")
    assert "layout" not in state
    gate = play(state, "a01", {"gate": find, "train": 1, "station": 1, "exit": 1, "left": 1, "find": 1})
    assert {"subway", "stationHint", "right", "turnHint" if find else "leftHint"} <= gate.keys()
    assert state["cast"] == CAST[pair]
    assert {beat["who"] for beat in gate["meet"]["beats"]} & set(CAST[pair]) == {CAST[pair][1]}
    assert ("bakery" in gate) == (CAST[pair][1] == "Xu Ning")
    assert ("noodles" in said(gate["message"])) == bool(food)
    assert gate["memory"]["scene"] == ("passage" if find else "printshop")
    assert state["gate_choice"] == ("find" if find else "wait")
    assert state["keepsakes"] == ["window-photo", "gate-photo", "studio-key"]
    assert state["layout"] == {**STARTER, "decor": "desk_right"}
    assert state["styles"] == {"decor": "photo_frame"}
    state["layout"]["lamp"] = "desk_right"
    saved = deepcopy(state)
    play(state, "p01", {"notes": 1-quiet, "window": 1-food})
    play(state, "a01", {"gate": 1-find})
    assert state == saved


def test_resume_v1():
    state = {"unlocked": ["p01", "a01"], "cast": CAST["fm"], "runs": {
        "p01": {"version": 1, "history": [["start", 0], ["hello", 0], ["mail", 0]],
                "node": "window", "replay": False}}}
    play(state, "p01", {"window": 1})
    assert state["question"] == "food" and "disclosure" not in state
    state["runs"]["a01"] = {"version": 1, "node": "key", "replay": False,
                            "history": [["start", 0], ["gate", 1], ["find", 0]]}
    play(state, "a01", {})
    assert state["gate_choice"] == "find"
    assert "window-photo" in state["keepsakes"]


def test_reader_annotations_and_listening_prompts():
    from app.services.arrival import script

    state = {"profile": {"preferred": "Dawid"}, "cast": ["Yue", "Xu Ning"]}
    for key, checks in (("p01", {"first", "second"}), ("a01", {"station", "exit", "find"})):
        nodes = script(key, state, {"history": []})
        assert {k for k, v in nodes.items() if v["listening"]} == checks
        for line in nodes.values():
            if line["listening"]:
                assert mandarin(line) and len(line["choices"]) > 1
            for zh, py, _ in mandarin(line):
                assert sum(c.isalpha() for c in zh) == len(py.split()), line["id"]
        if key == "p01":
            before, phrase, _ = nodes["wait"]["beats"][0]["text"]
            assert before == "Wait, Dawid, "
            assert phrase[2] == "Hangzhou??"


def test_scene_text():
    parse.cache_clear()
    assert parse("""
        I waited.
        Friend (laugh): {好。|Hǎo.|OK.} Let's go.""", friend="Xu Ning") == [
        dict(who="", pose="", text=["I waited."]),
        dict(who="Xu Ning", pose="laugh", text=[["好。", "Hǎo.", "OK."], " Let’s go."]),
    ]
    with pytest.raises(AssertionError):
        parse("Nobody: Hello.")


def test_reader_can_report_several_blocks_at_once():
    state = {"unlocked": ["p01"], "profile": {}}
    chapter(state, "start", "p01", -1)
    blocks = public_state(state, [], 1, 0, date(2026, 9, 1))["runs"]["p01"]["blocks"]
    passed = len(blocks) - 1
    assert passed
    with pytest.raises(HTTPException):
        chapter(deepcopy(state), "advance", "p01", -1, passed + 1)
    chapter(state, "advance", "p01", -1, passed)
    run = state["runs"]["p01"]
    assert run["node"] == blocks[-1]["id"]
    assert run["history"] == [[block["id"], 0] for block in blocks[:-1]]
    chapter(state, "advance", "p01", 0)
    assert run["node"] == blocks[-1]["choices"][0][1]
