from datetime import datetime, timedelta, timezone

from app.schemas import MemoryItem
from app.services.extraction import (
    is_idle,
    messages_after,
    transcript_from_messages,
    unique_memories,
)


def test_only_messages_after_the_marker_are_extracted():
    rows = [
        {"id": 1, "role": "assistant", "text": "Hi", "extra": {}},
        {"id": 2, "role": "user", "text": "I like tea", "extra": {}},
        {"id": 3, "role": "assistant", "text": "Tea is great", "extra": {}},
    ]
    assert [row["id"] for row in messages_after(rows, 0)] == [1, 2, 3]
    assert [row["id"] for row in messages_after(rows, 3)] == []

    rows += [
        {"id": 4, "role": "user", "text": "I live in Berlin", "extra": {}},
        {"id": 5, "role": "assistant", "text": "Berlin sounds nice", "extra": {}},
    ]
    fresh = messages_after(rows, 3)
    assert [row["id"] for row in fresh] == [4, 5]
    assert "I like tea" not in transcript_from_messages(fresh)
    assert "I live in Berlin" in transcript_from_messages(fresh)


def test_extract_add_messages_extract_again_has_no_duplicate_memories():
    rows = [
        {"id": 1, "role": "assistant", "text": "Hi", "extra": {}},
        {"id": 2, "role": "user", "text": "I like tea", "extra": {}},
        {"id": 3, "role": "assistant", "text": "Tea is great", "extra": {}},
    ]
    stored: list[str] = []
    last_id: int | None = 0

    first = messages_after(rows, last_id)
    assert [row["id"] for row in first] == [1, 2, 3]
    first_additions = unique_memories(
        stored, [MemoryItem(kind="preference", content="Likes tea")]
    )
    stored.extend(m.content for m in first_additions)
    assert stored == ["Likes tea"]
    last_id = max(row["id"] for row in first)

    rows += [
        {"id": 4, "role": "user", "text": "I moved to Berlin", "extra": {}},
        {"id": 5, "role": "assistant", "text": "Berlin is a big city", "extra": {}},
    ]
    second = messages_after(rows, last_id)
    assert [row["id"] for row in second] == [4, 5]
    # The model repeats the earlier memory and adds a new one.
    second_additions = unique_memories(
        stored,
        [
            MemoryItem(kind="preference", content="Likes tea"),
            MemoryItem(kind="fact", content="Lives in Berlin"),
        ],
    )
    stored.extend(m.content for m in second_additions)
    assert stored == ["Likes tea", "Lives in Berlin"]
    assert len(stored) == len(set(stored))


def test_duplicate_memories_are_folded_before_insertion():
    existing = ["Likes tea"]
    additions = unique_memories(
        existing,
        [
            MemoryItem(kind="preference", content="  likes   TEA "),
            MemoryItem(kind="fact", content="Lives in Berlin"),
            MemoryItem(kind="fact", content="Lives in Berlin"),
        ],
    )
    assert [memory.content for memory in additions] == ["Lives in Berlin"]


def test_idle_extraction_threshold_is_30_minutes():
    now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
    assert is_idle(now - timedelta(minutes=29), now) is False
    assert is_idle(now - timedelta(minutes=30), now) is True
    assert is_idle(None, now) is False
