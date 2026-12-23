"""Autumn and winter. Node IDs and choice order are persistent save data."""
from types import SimpleNamespace

from . import autumn, winter
from .scene import Script
from .studio import put

TITLES = {
    "a02": "Four Bare Walls", "a03": "In Person", "a04": "Two Bowls",
    "a05": "The Chipped Cup", "a06": "Rain Check",
    "w01": "The First Cold Morning", "w02": "A Seat by the Window",
    "w03": "A Long Way Home", "w04": "Things Left Unsaid",
    "w05": "One More Pair of Chopsticks", "w06": "Fireworks",
}
OUTCOMES = {
    "a02": ("bedside", "window"),
    "a04": ("carry", "record", "green", "plain"),
    "a05": ("tea", "plants", "meal", "watch"),
    "a06": ("picture", "bus"),
    "w01": ("rack", "tables"),
    "w02": ("repeat", "headphones"),
    "w03": ("sent", "draft", "solo", "sour", "spicy"),
    "w04": ("dates", "page"),
    "w05": ("kitchen", "bench"),
    "w06": ("side", "cover"),
}
JOBS = {"tea", "plants", "meal"}


def finish(state, key, run):
    visited = {n for n, _ in run["history"]} | {run["node"]}
    if key != "visit":
        state.setdefault("done", []).append(key)
        state.setdefault("story_choices", {})[key] = [
            n for n in OUTCOMES.get(key, ()) if n in visited
        ]
    if key in ("visit", "a05", "w05"):
        jobs = set(state.get("visits", [])) | (visited & JOBS)
        state["visits"] = sorted(jobs)
        if JOBS <= jobs and "celadon" not in state.setdefault("keepsakes", []):
            state["keepsakes"].append("celadon")
            if "layout" in state:
                put(state, "tea")


GIFT = """
    Grandma gave me something on her way past. It was wrapped in newspaper, and it was really heavy.
    Inside there was a green teapot, with six little cups packed in round it.
    Me: Is this for me?"""
GIFT_NOTE = """
    She'd gone back to the kitchen. There was a note in with the cups.
    Grandma: I needed the space in the cupboard. Bring the newspaper back, it's got the scores on it."""


def script(key, state, run):
    musician, friend = state["cast"]
    visited = {n for n, _ in run["history"]} | {run["node"]}
    at = SimpleNamespace(
        musician=musician, friend=friend, ning=friend == "Xu Ning", tong=musician == "Chen Yutong",
        lake=state.get("question") == "lake", shop=state.get("gate_choice") == "wait",
        choices=state.get("story_choices", {}), visited=visited)
    story = Script("studio", musician, friend)

    def gift():
        if JOBS <= set(run["visits"]) | (visited & JOBS) and not run["gifted"]:
            story.add("parcel", GIFT, cue="reveal")
            story.add("note", GIFT_NOTE)

    match key:
        case "a02": autumn.four_bare_walls(story, at)
        case "a03": autumn.in_person(story, at)
        case "a04": autumn.two_bowls(story, at)
        case "a05" | "visit": autumn.tea_stall(story, at, key, state, run, gift)
        case "a06": autumn.rain_check(story, at)
        case "w01": winter.first_cold_morning(story, at)
        case "w02": winter.window_seat(story, at)
        case "w03": winter.long_way_home(story, at)
        case "w04": winter.things_left_unsaid(story, at)
        case "w05": winter.one_more_pair(story, at, run, gift)
        case "w06": winter.fireworks(story, at)
    return story.nodes
