"""Guards for correction quotes (correction accuracy rules).

The LLM chooses which errors are clear. This module enforces the one mechanical
rule the code can check: an ``original`` quote must come from the student's own
message, never from words the model supplied.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from app.schemas import Correction


def _compact(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def quote_is_from_student(original: str, student_text: str) -> bool:
    quote = _compact(original)
    return bool(quote) and quote in _compact(student_text)


def guard_corrections(
    corrections: Iterable[Correction], student_text: str
) -> list[dict[str, Any]]:
    """Return correction dicts using only quotes the student actually wrote.

    A correction whose quote is not a verbatim span keeps the corrected version
    but drops the fake quote. A no-op correction (same text before and after)
    is not an error and is dropped.
    """
    kept: list[dict[str, Any]] = []
    for correction in corrections:
        corrected = (correction.corrected or "").strip()
        if not corrected:
            continue
        original = (correction.original or "").strip()
        if original and not quote_is_from_student(original, student_text):
            original = ""
        if original and _compact(original) == _compact(corrected):
            continue
        item = correction.model_dump()
        item["original"] = original
        item["corrected"] = corrected
        kept.append(item)
    return kept
