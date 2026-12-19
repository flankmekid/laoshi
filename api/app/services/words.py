"""Find or create dictionary entries and add them to a deck."""

from __future__ import annotations

import json
from typing import Any

from psycopg import AsyncConnection

from app.schemas import DeckItem
from app.services.tokenize import CJK_CHAR, pinyin_for, plain_pinyin


class UnknownWord(ValueError):
    pass


async def resolve_word(conn: AsyncConnection, item: DeckItem) -> tuple[int, str]:
    if item.word_id is not None:
        cur = await conn.execute(
            "select id, hanzi from public.words where id = %s", (item.word_id,)
        )
        found = await cur.fetchone()
        if found is None:
            raise UnknownWord(f"word {item.word_id} not found")
        return found["id"], found["hanzi"]

    hanzi = (item.hanzi or "").strip()
    if not CJK_CHAR.search(hanzi):
        raise UnknownWord("hanzi is required for a new deck item")
    cur = await conn.execute(
        "select id, hanzi from public.words where hanzi = %s "
        "order by (hsk_band is null), hsk_band nulls last, id limit 1",
        (hanzi,),
    )
    found = await cur.fetchone()
    if found:
        return found["id"], found["hanzi"]

    pinyin = (item.pinyin or "").strip() or pinyin_for(hanzi)
    meanings = [str(m).strip() for m in (item.meanings or []) if str(m).strip()][:6]
    cur = await conn.execute(
        "insert into public.words (hanzi, pinyin, pinyin_plain, meanings, source) "
        "values (%s, %s, %s, %s::jsonb, 'user') "
        "on conflict (hanzi, pinyin) do update set hanzi = excluded.hanzi returning id",
        (hanzi, pinyin, plain_pinyin(pinyin), json.dumps(meanings, ensure_ascii=False)),
    )
    return (await cur.fetchone())["id"], hanzi


async def add_words(
    conn: AsyncConnection, user_id: str, items: list[DeckItem], added_from: str
) -> list[dict[str, Any]]:
    """Add words to the deck. Words that are already there keep their schedule."""
    results = []
    async with conn.transaction():
        for item in items:
            word_id, hanzi = await resolve_word(conn, item)
            cur = await conn.execute(
                "insert into public.user_words (user_id, word_id, added_from) "
                "values (%s, %s, %s) on conflict (user_id, word_id) do nothing returning id",
                (user_id, word_id, added_from),
            )
            added = await cur.fetchone() is not None
            results.append({"word_id": word_id, "hanzi": hanzi, "added": added})
    return results
