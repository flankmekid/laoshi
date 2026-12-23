"""Versioned short scenes for the first playable. Transitions stay server-side."""
from __future__ import annotations

import random
from datetime import date

from . import arrival, seasons, studio
from .scene import proceeds
from .studio import STARTER, require

CAST = {
    "ff": ["Chen Yutong", "Xu Ning"], "fm": ["Chen Yutong", "Lin Haoran"],
    "mf": ["Chen Yu", "Xu Ning"], "mm": ["Chen Yu", "Lin Haoran"],
}
QUESTIONS = {
    "p01": [
        ("你好，我叫小林。", "Hi, I’m Xiaolin.", "Where is Xiaolin?", "Goodbye, Xiaolin."),
        ("名字", "Name", "City", "Friend"),
        ("认识", "To know someone", "To read", "To buy"),
        ("我也是。", "Me too.", "Only me.", "Who am I?"),
        ("你叫什么名字？", "What’s your name?", "Where do you live?", "How are you?"),
    ],
    "a01": [
        ("从右边的出口出去。", "Take the exit on the right.", "Turn left at the station.", "Take the train."),
        ("地铁", "Subway", "Bike", "Bus"),
        ("下一站", "Next stop", "Last night", "Next month"),
        ("出口", "Exit", "Platform", "Ticket"),
        ("在左边。", "On the left.", "On the right.", "Upstairs."),
    ],
}
GATES = {
    "p01": ("introductions", ["你好", "叫", "名字", "认识", "也"], "A New Contact"),
    "a01": ("city-navigation", ["地铁", "站", "出口", "左边", "右边"], "The Wrong Gate"),
}
VERSION = 2


def line(speaker, zh, py, en, dest=None, pose="listen", scene="study"):
    choices = ([["Continue", dest]] if isinstance(dest, str) else dest) or []
    return dict(beats=[dict(who=speaker, pose="", text=[[zh, py, en]])], choices=choices, pose=pose, scene=scene)


def script(key, state):
    nodes = first_version(key, state)
    for name, node in nodes.items():
        node["id"] = name
        node["legacy"] = True
    return nodes


def first_version(key, state):
    if key == "p01":
        name = state.get("profile", {}).get("preferred")
        greeting = f"{name}, can you hear me?" if name else "Can you hear me?"
        return {
            "start": line("Yue", "听得见吗？", "Tīng de jiàn ma?", greeting,
                          [["听得见。 · Yes", "hello"], ["请再说一遍。 · Again, please", "slow"]], "welcome"),
            "slow": line("Yue", "你好。", "Nǐ hǎo.", "Hello. Let’s take it slowly.", "hello", "explain"),
            "hello": line("Yue", "我叫林月。", "Wǒ jiào Lín Yuè.", "I’m Lin Yue. Where will you be studying?", "mail", "book"),
            "mail": line("Exchange office", "杭州", "Hángzhōu", "Your exchange placement has been confirmed. You’re going to Hangzhou.", "window"),
            "window": line("Yue", "我也在杭州！", "Wǒ yě zài Hángzhōu!", "I’m in Hangzhou too! Look outside my window.",
                           [["西湖远吗？ · Is West Lake far?", "lake"], ["你喜欢吃什么？ · What do you like to eat?", "food"]], "surprise"),
            "lake": line("Yue", "不远。", "Bù yuǎn.", "It’s close. I’ll show you the quiet side of the lake.", pose="proud"),
            "food": line("Yue", "我喜欢吃面。", "Wǒ xǐhuan chī miàn.", "Noodles. I know a little place near campus.", pose="laugh"),
        }
    volunteer = state["cast"][1]
    lake = state.get("question") == "lake"
    return {
        "start": line("Yue", "到了吗？", "Dào le ma?", "Have you arrived? " +
                      ("Save time for our walk by the lake." if lake else "The noodle shop is still open."), "gate"),
        "gate": line(volunteer, "我在东门。", "Wǒ zài dōngmén.", "I’m at the east gate. " +
                     ("It’s by the bakery. Wait, which bakery are you at?" if volunteer == "Xu Ning"
                      else "I sent you a photo. That’s my thumb covering the number."),
                     [["请等一下。 · Please wait", "wait"], ["我自己找。 · I’ll find it", "find"]],
                     pose="surprised" if volunteer == "Xu Ning" else "amused", scene="gate"),
        "wait": line(volunteer, "我来接你。", "Wǒ lái jiē nǐ.", "I’ll come and meet you.", "key", pose="concerned", scene="gate"),
        "find": line(volunteer, "往左走。", "Wǎng zuǒ zǒu.", "Go left. I can see you now!", "key", pose="delighted", scene="gate"),
        "key": line(volunteer, "这是你的钥匙。", "Zhè shì nǐ de yàoshi.", "Here’s your key. Welcome to Hangzhou.", pose="delighted", scene="room"),
    }


def gates(state, completed, words):
    result = []
    unlocked = state.setdefault("unlocked", [])
    for key, (lesson, targets, title) in GATES.items():
        ready = key == "p01" or "p01" in state.get("done", [])
        hits = [w for w in targets if w in words]
        if ready and lesson in completed and len(hits) >= 3 and key not in unlocked:
            unlocked.append(key)
            if state.get("quiz", {}).get("key") == key:
                del state["quiz"]
        result.append(dict(id=key, lesson=lesson, title=title if key in unlocked else "?",
                           ready=ready, unlocked=key in unlocked, learned=lesson in completed,
                           hits=len(hits), missing=[w for w in targets if w not in words],
                           complete=key in state.get("done", [])))
    # Later chapters teach and check comprehension inside the scene.
    # These unlocks are derived so old saves need no migration.
    for key, title in seasons.TITLES.items():
        ready = result[-1]["complete"]
        result.append(dict(id=key, lesson="", title=title if ready else "?",
                           ready=ready, unlocked=ready, learned=False, hits=0, missing=[],
                           complete=key in state.get("done", [])))
    return result


def run_script(key, state, run):
    # Never reinterpret a partially played chapter using a different choice order.
    require(run["version"] in (1, VERSION))
    if key in seasons.TITLES or key == "visit":
        return seasons.script(key, state, run)
    if run["version"] == 1:
        return script(key, state)
    return arrival.script(key, state, run)


def complete(state, key, run):
    if key in seasons.TITLES or key == "visit":
        seasons.finish(state, key, run)
        return
    visited = {n for n, _ in run["history"]} | {run["node"]}
    state.setdefault("done", []).append(key)
    memories = state.setdefault("keepsakes", [])
    if key == "p01":
        state["question"] = "lake" if "lake" in visited else "food"
        if run["version"] == VERSION:
            state["study_goal"] = next(g for g in arrival.GOALS if g in visited)
            state["disclosure"] = "tell" if "tell" in visited else "quiet"
            if "quiet" in visited:
                state["intro_advice"] = "keep" if "keep" in visited else "lesson"
    else:
        state["layout"] = STARTER.copy()
        state["room"] = "studio"
        state["gate_choice"] = "wait" if "wait" in visited else "find"
    grants = ["window-photo"]
    if key == "a01":
        grants.extend(["gate-photo", "studio-key"])
    memories.extend(item for item in grants if item not in memories)


def onward(key, state, run):
    """The current block and those a reader reaches without making a choice."""
    ahead = {**run, "history": list(run["history"])}
    blocks = []
    while True:
        block = run_script(key, state, ahead)[ahead["node"]]
        blocks.append(block)
        if not proceeds(block):
            return blocks
        ahead["history"].append([ahead["node"], 0])
        ahead["node"] = block["choices"][0][1]


def chapter(state, op, key, number, skip=0):
    later = key in seasons.TITLES or key == "visit"
    if later:
        require(op in ("start", "advance"))
        order = ["a01", *seasons.TITLES]
        previous = "a05" if key == "visit" else order[order.index(key) - 1]
        require(previous in state.get("done", []))
    else:
        require(key in GATES)
        require(key == "p01" or "p01" in state.get("done", []))
    if op == "quiz":
        require(key not in state["unlocked"])
        order = list(range(5))
        random.shuffle(order)
        state["quiz"] = {"key": key, "order": order, "index": 0, "points": 0, "core": False}
        next_question(state["quiz"])
    elif op == "answer":
        quiz = state.get("quiz")
        require(quiz and quiz["key"] == key and number in range(3))
        if quiz["options"][number] == 1:
            quiz["points"] += 1
            if quiz["order"][quiz["index"]] == 0:
                quiz["core"] = True
        quiz["index"] += 1
        if quiz["index"] == 5:
            if quiz["points"] >= 3 and quiz["core"]:
                state["unlocked"].append(key)
            state["score"] = dict(key=key, hits=quiz["points"], core=quiz["core"])
            del state["quiz"]
        else:
            next_question(quiz)
    elif op == "start":
        require(later or key in state["unlocked"])
        if key == "a01" and not state.get("cast"):
            pref = state.get("profile", {}).get("pair", "random")
            state["cast"] = CAST.get(pref) or random.choice(list(CAST.values()))
        state.setdefault("runs", {}).setdefault(key, {
            "version": VERSION, "node": "start", "history": [],
            "replay": key in state.get("done", []),
            "visits": list(state.get("visits", [])),
            "gifted": "celadon" in state.get("keepsakes", []),
        })
    else:
        run = state.get("runs", {}).get(key)
        require(run)
        # The reader turns pages on its own and reports how far it got.
        for _ in range(skip):
            block = run_script(key, state, run)[run["node"]]
            require(proceeds(block))
            run["history"].append([run["node"], 0])
            run["node"] = block["choices"][0][1]
        if skip and number == -1:
            return
        node = run["node"]
        choices = run_script(key, state, run)[node]["choices"]
        if choices:
            require(number in range(len(choices)))
            run["history"].append([node, number])
            run["node"] = choices[number][1]
            return
        require(number == 0)
        if not run["replay"]:
            complete(state, key, run)
            if "layout" in state:
                studio.give(state, key)
        del state["runs"][key]


def next_question(quiz):
    quiz["options"] = random.sample([1, 2, 3], 3)


def public_state(state, cards, revision, coins, today):
    result = {k: v for k, v in state.items() if k not in {"quiz", "runs", "cast"}}
    if "layout" in state:
        result.update(studio.public(state))
    result.update(cards=cards, revision=revision, coins=coins, runs={}, shop=studio.shelf())
    if state.get("cast"):
        result["volunteer"] = state["cast"][1]
        if "a04" in state.get("done", []):
            result["musician"] = state["cast"][0]
    for key, run in state.get("runs", {}).items():
        nodes = run_script(key, state, run)
        result["runs"][key] = dict(blocks=onward(key, state, run), replay=run["replay"],
            history=[dict(block=nodes[n], answer="" if proceeds(nodes[n]) else nodes[n]["choices"][i][0])
                     for n, i in run["history"]])
    if q := state.get("quiz"):
        row = QUESTIONS[q["key"]][q["order"][q["index"]]]
        result["quiz"] = dict(key=q["key"], index=q["index"], text=row[0],
                              options=[row[i] for i in q["options"]])
    if state.get("watered") and state.get("growth") == 3:
        result["droop"] = (today - date.fromisoformat(state["watered"])).days >= 7
    result["today"] = today.isoformat()
    return result
