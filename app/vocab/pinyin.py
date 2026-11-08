"""Pinyin helpers built on pypinyin."""

import re
import unicodedata

from pypinyin import Style, lazy_pinyin
from pypinyin.contrib.tone_convert import to_tone

_HAS_TONE_DIGIT = re.compile(r"[a-zü:]+[0-5]", re.IGNORECASE)


def from_hanzi(hanzi: str) -> str:
    """Tone-marked pinyin, one syllable per hanzi, space separated: 你好 -> 'nǐ hǎo'."""
    return " ".join(s for s in lazy_pinyin(hanzi, style=Style.TONE, errors="ignore") if s.strip())


def normalize(pinyin: str) -> str:
    """Turn tone numbers into tone marks ('ni3 hao3' -> 'nǐ hǎo'). Tone-marked input is kept."""
    p = " ".join(pinyin.replace("u:", "ü").split())
    if not _HAS_TONE_DIGIT.search(p):
        return p
    out = []
    for token in p.split(" "):
        # Split 'ni3hao3' into syllables at the tone digits.
        parts = re.findall(r"[^\d\s]+[0-5]?", token) or [token]
        out.append(" ".join(to_tone(x.replace("v", "ü")) for x in parts))
    return " ".join(out)


def plain(pinyin: str) -> str:
    """Search key: no tones, no spaces or punctuation, lowercase. 'Nǐ hǎo' -> 'nihao'."""
    # NFD splits ü/ǖ/ǘ/ǚ/ǜ into u + diaeresis (+ tone mark); map u+diaeresis to v first.
    s = unicodedata.normalize("NFD", pinyin.lower().replace("u:", "v"))
    s = s.replace("ü", "v")
    no_marks = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z]", "", no_marks)
