from __future__ import annotations

from typing import Any

from app.schemas import BAND_LABELS
from app.services.context import normalize_style


def character_out(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "personality": row["personality"],
        "teaching_style": normalize_style(row),
        "voice_id": row.get("voice_id"),
        "avatar_parts": row.get("avatar_parts") or {},
        "active": bool(row.get("active")),
        "created_at": row.get("created_at"),
    }


def word_public(row: dict[str, Any]) -> dict[str, Any]:
    band = row.get("hsk_band")
    return {
        "id": row["id"],
        "hanzi": row["hanzi"],
        "traditional": row.get("traditional"),
        "pinyin": row["pinyin"],
        "pinyin_numbered": row.get("pinyin_numbered"),
        "meanings": list(row.get("meanings") or []),
        "hsk_band": band,
        "hsk_label": BAND_LABELS.get(band) if band else None,
        "frequency_rank": row.get("frequency_rank"),
        "source": row.get("source"),
        "pos": list(row.get("pos") or []),
        "example_zh": row.get("example_zh"),
        "example_pinyin": row.get("example_pinyin"),
        "example_en": row.get("example_en"),
    }


def word_with_state(row: dict[str, Any]) -> dict[str, Any]:
    item = word_public(row)
    item.update(
        {
            "user_word_id": row.get("user_word_id"),
            "in_deck": row.get("user_word_id") is not None,
            "known": bool(row.get("known")),
            "state": row.get("state"),
            "due": row.get("due"),
            "reps": row.get("reps"),
            "lapses": row.get("lapses"),
            "last_rating": row.get("last_rating"),
            "added_from": row.get("added_from"),
        }
    )
    return item
