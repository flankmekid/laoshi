"""Story text. A block is one save point and each of its lines is one click.

    I pushed the door.                          narration
    Yue: Oh.                                    speech
    Yue (laugh): {拉。|Lā.|Pull.} It says pull.   speech with a pose and Mandarin
"""
import re
from functools import lru_cache

SPEECH = re.compile(r"([A-Z?][\w’'?]*(?: [\w’']+){0,3})(?: \((\w+)\))?: (.+)")
PHRASE = re.compile(r"\{([^{}|]+)\|([^{}|]+)\|([^{}|]+)\}")
SPEAKERS = frozenset({
    "Me", "Yue", "Grandma", "Xia", "Friend", "Musician", "Lin Haoran", "Xu Ning", "Chen Yu", "Chen Yutong",
    "Caretaker", "Clerk", "Announcement", "Attendant", "Shop owner", "Print shop owner", "Owner", "Cook",
    "Cashier", "Passerby", "Photographer", "Guest", "Auntie Fang", "Cousin", "Fourth player", "Student",
    "Message", "Email", "Woman", "Man", "Boy", "Girl", "Driver", "Neighbor", "???",
})


@lru_cache(maxsize=8192)
def parse(text, musician="", friend=""):
    beats = []
    for row in text.strip().split("\n"):
        who, pose, said = "", "", row.strip().replace("'", "’")
        if match := SPEECH.fullmatch(said):
            who, pose, said = match.groups()
            assert who in SPEAKERS, row
            who = {"Friend": friend, "Musician": musician}.get(who, who)
        parts = []
        end = 0
        for phrase in PHRASE.finditer(said):
            if before := said[end:phrase.start()]:
                parts.append(before)
            parts.append(list(phrase.groups()))
            end = phrase.end()
        if rest := said[end:]:
            parts.append(rest)
        beats.append(dict(who=who, pose=pose or "", text=parts))
    return beats


def proceeds(line):
    """Whether a click moves on without a decision."""
    return [label for label, _ in line["choices"]] == ["Continue"]


class Script:
    """Blocks run on to the next one added unless they name a destination."""

    def __init__(self, scene, musician="", friend=""):
        self.nodes = {}
        self.scene = scene
        self.cast = musician, friend
        self.open = None

    def add(self, name, text, dest=None, *, pose="listen", card="", cue="", listening=False, alone=False):
        assert name not in self.nodes, name
        if self.open:
            self.nodes[self.open]["choices"] = [["Continue", name]]
        self.open = name if dest is None else None
        self.nodes[name] = dict(
            id=name, scene=self.scene, beats=parse(text, *self.cast), pose=pose, card=card, cue=cue,
            listening=listening, alone=alone,
            choices=[["Continue", dest]] if isinstance(dest, str) else dest or [])

    def check(self, name, text, right, wrong, hint, *, card="", reverse=False):
        """A question about the Mandarin in the block. A wrong answer gets a hint and another go."""
        answers = [[right, name + "_ok"], [wrong, name + "_hint"]]
        self.add(name, text, answers[::-1] if reverse else answers, card=card)
        self.add(name + "_hint", hint, [[right, name + "_ok"]])
