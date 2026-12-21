from copy import deepcopy
from datetime import date
from itertools import product

import pytest

from app.services.exchange import CAST, STARTER, chapter, public_state, run_script


def play(state, key, selections):
    chapter(state, "start", key, -1)
    run = state["runs"][key]
    prior = len(run["history"])
    path = {}
    while key in state["runs"]:
        node = run["node"]
        assert node not in path
        line = run_script(key, state, run)[node]
        assert line["en"] and bool(line["zh"]) == bool(line["py"])
        path[node] = line
        if len(path) % 8 == 1:
            view = public_state(state, [], 1, 0, date(2026, 9, 1))
            assert view["runs"][key]["line"] == line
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
    assert gate["meet"]["speaker"] == CAST[pair][1]
    assert ("bakery" in gate) == (CAST[pair][1] == "Xu Ning")
    assert ("noodles" in gate["message"]["en"]) == bool(food)
    assert gate["memory"]["scene"] == ("passage" if find else "printshop")
    assert state["gate_choice"] == ("find" if find else "wait")
    assert state["keepsakes"] == ["window-photo", "gate-photo", "studio-key"]
    assert state["layout"] == STARTER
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
                assert line["zh"] and len(line["choices"]) > 1 and "inline" not in line
                continue
            if line["zh"]:
                assert sum(c.isalpha() for c in line["zh"]) == len(line["py"].split()), line["id"]
        if key == "p01":
            assert nodes["wait"]["inline"]["before"] == "Wait, Dawid, "
            assert nodes["wait"]["inline"]["meaning"] == "Hangzhou?"
