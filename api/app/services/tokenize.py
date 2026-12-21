"""Segment mixed English/Chinese text into UI tokens, and pinyin helpers."""

from __future__ import annotations

import logging
import re
import unicodedata
from collections.abc import Callable
from typing import Any

import jieba
from pypinyin import Style, lazy_pinyin

jieba.setLogLevel(logging.WARNING)

CJK = "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
_CJK_RUN = re.compile(f"[{CJK}]+")
CJK_CHAR = re.compile(f"[{CJK}]")
_NON_CJK = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?|\d+(?:[.,]\d+)*|\s+|[^A-Za-z\d\s]+")
_LATIN_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")

Lookup = Callable[[str], dict[str, Any] | None]

_TONE_MARKS = "āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ"
_TONE_VOWELS = {
    "a": "āáǎà",
    "o": "ōóǒò",
    "e": "ēéěè",
    "i": "īíǐì",
    "u": "ūúǔù",
    "ü": "ǖǘǚǜ",
}


def numbered_to_marked(numbered: str) -> str:
    """CC-CEDICT style "ni3 hao3" / "nu:3" to tone marks "nǐ hǎo" / "nǚ"."""
    out: list[str] = []
    for syllable in numbered.split():
        match = re.match(r"^(.*?)([0-5])$", syllable)
        base = syllable.replace("u:", "ü").replace("U:", "Ü")
        if match is None:
            out.append(base.replace("v", "ü").replace("V", "Ü"))
            continue
        base = (
            match.group(1)
            .replace("u:", "ü")
            .replace("U:", "Ü")
            .replace("v", "ü")
            .replace("V", "Ü")
        )
        tone = int(match.group(2))
        if 1 <= tone <= 4:
            lower = base.lower()
            index = None
            if "a" in lower:
                index = lower.index("a")
            elif "o" in lower:
                index = lower.index("o")
            elif "e" in lower:
                index = lower.index("e")
            elif "iu" in lower:
                index = lower.index("iu") + 1
            elif "ui" in lower:
                index = lower.index("ui") + 1
            elif "ü" in lower:
                index = lower.index("ü")
            elif "i" in lower:
                index = lower.rindex("i")
            elif "u" in lower:
                index = lower.rindex("u")
            if index is not None:
                vowel = lower[index]
                base = base[:index] + _TONE_VOWELS[vowel][tone - 1] + base[index + 1 :]
        out.append(base)
    return " ".join(out)


def pinyin_for(text: str) -> str:
    """Pinyin with tone marks, space separated."""
    return " ".join(lazy_pinyin(text, style=Style.TONE))


def plain_pinyin(pinyin: str) -> str:
    """Search form: lower case, no tone marks, no spaces, ü written as v."""
    lowered = pinyin.lower()
    for ch in "üǖǘǚǜ":
        lowered = lowered.replace(ch, "v")
    decomposed = unicodedata.normalize("NFKD", lowered)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", "", stripped)


def word_count(tokens: list[dict[str, Any]]) -> int:
    return sum(1 for t in tokens if t.get("lang") in ("zh", "en"))


def _plain(text: str, lang: str, kind: str) -> dict[str, Any]:
    return {"text": text, "lang": lang, "kind": kind}


def _latin_tokens(run: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for piece in _NON_CJK.findall(run):
        if not piece:
            continue
        if piece.isspace():
            out.append(_plain(piece, "space", "space"))
        elif _LATIN_WORD.fullmatch(piece):
            out.append(_plain(piece, "en", "word"))
        elif _NUMBER.fullmatch(piece):
            out.append(_plain(piece, "other", "other"))
        else:
            out.append(_plain(piece, "punct", "punct"))
    return out


def candidate_words(text: str) -> list[str]:
    """Distinct Chinese pieces jieba would produce, for a single dictionary lookup."""
    found: list[str] = []
    seen: set[str] = set()
    for match in _CJK_RUN.finditer(text):
        for piece in jieba.lcut(match.group(0)):
            if piece and CJK_CHAR.search(piece) and piece not in seen:
                seen.add(piece)
                found.append(piece)
    return found


def parts_of(piece: str) -> list[str]:
    """Every shorter word that `piece` could be made of."""
    size = len(piece)
    return [
        piece[start:end]
        for start in range(size)
        for end in range(start + 1, size + 1)
        if end - start < size
    ]


def compose_traditional(piece: str, lookup: Lookup) -> str:
    """Traditional form of a compound that has no dictionary entry, from its longest parts."""
    out = ""
    start = 0
    while start < len(piece):
        for end in range(len(piece), start, -1):
            entry = lookup(piece[start:end])
            if entry or end == start + 1:
                out += (entry or {}).get("traditional") or piece[start:end]
                start = end
                break
    return out


def segment_text(
    text: str,
    lookup: Lookup,
    known_ids: set[int] | None = None,
    target_ids: set[int] | None = None,
) -> list[dict[str, Any]]:
    """Split `text` into tokens. Chinese tokens carry dictionary, pinyin and status."""
    known_ids = known_ids or set()
    target_ids = target_ids or set()
    tokens: list[dict[str, Any]] = []
    pos = 0

    def add_zh(piece: str, reading: str) -> None:
        if not CJK_CHAR.search(piece):
            tokens.append(_plain(piece, "punct", "punct"))
            return
        entry = lookup(piece) or {}
        word_id = entry.get("id")
        known = bool(word_id in known_ids) if word_id is not None else False
        target = bool(word_id in target_ids) if word_id is not None else False
        tokens.append(
            {
                "text": piece,
                "lang": "zh",
                "kind": "word",
                "word_id": word_id,
                # A lone character such as 还 or 长 is read by its sentence, not by
                # whichever dictionary entry comes first.
                "pinyin": reading
                if len(piece) == 1
                else entry.get("pinyin") or reading,
                "traditional": entry.get("traditional") or compose_traditional(piece, lookup),
                "meanings": list(entry.get("meanings") or []),
                "hsk_band": entry.get("hsk_band"),
                "known": known,
                "is_target": target,
                "is_new": not known and not target,
            }
        )

    for match in _CJK_RUN.finditer(text):
        if match.start() > pos:
            tokens.extend(_latin_tokens(text[pos : match.start()]))
        readings = lazy_pinyin(match.group(0), style=Style.TONE, errors=list)
        if match.group(0) == "哦":
            # Acknowledgement vs. a question or an explicit pronunciation example.
            after = text[match.end():].lstrip()
            if re.match(r"[?？]|(?:with (?:a )?)?(?:rising|second) tone|ó\b", after, re.I):
                readings = ["ó"]
            elif not after or re.match(
                r"[,，。.!！]|(?:with (?:a )?)?(?:falling|fourth) tone|ò\b", after, re.I
            ):
                readings = ["ò"]
        start = 0
        for piece in jieba.lcut(match.group(0)):
            add_zh(piece, " ".join(readings[start : start + len(piece)]))
            start += len(piece)
        pos = match.end()
    if pos < len(text):
        tokens.extend(_latin_tokens(text[pos:]))
    return tokens
