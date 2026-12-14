"""Chat title rules: a short English title, at most five words."""

from __future__ import annotations

import re

MAX_TITLE_WORDS = 5
MAX_TITLE_CHARS = 120

_QUOTES = "\"'“”‘’"


def sanitize_title(value: str | None, *, max_words: int = MAX_TITLE_WORDS) -> str:
    """Trim a model- or user-supplied title to a compact single line.

    Generated titles are kept to at most five whitespace-separated words.
    The same helper trims an explicit rename to a single line, but keeps up
    to ``max_words`` as requested by the caller.
    """
    text = re.sub(r"\s+", " ", (value or "").strip())
    text = text.strip(_QUOTES).strip()
    words = text.split()
    if len(words) > max_words:
        words = words[:max_words]
    return " ".join(words)[:MAX_TITLE_CHARS].strip()


def user_title(value: str | None) -> str:
    """A user rename may be a little longer than the generated title."""
    text = re.sub(r"\s+", " ", (value or "").strip()).strip(_QUOTES).strip()
    return text[:MAX_TITLE_CHARS].strip()
