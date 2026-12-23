"""Which of the learner's own words Ink offers to write."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

STRUGGLING_WORDS = 12

# Words are grouped by how they are written, so two readings of one character appear once.
_EVENTS = """
    select e.id, coalesce(w.hanzi, e.character) as hanzi, w.frequency_rank,
           e.result, e.rating, e.assistance, e.occurred_at
      from public.skill_events e left join public.words w on w.id = e.word_id
     where e.user_id = %(user)s
"""


async def struggling_words(conn: AsyncConnection, user_id: str) -> list[str]:
    """Words forgotten once, or hard twice, in their last five graded attempts. Worst first.

    The learner's own grade wins over the shape check, as it does in the schedule.
    """
    cur = await conn.execute(
        f"""
        with recent as (
            select *, row_number() over (partition by hanzi order by occurred_at desc, id desc) as n
              from ({_EVENTS}) events
             where (rating is not null or result in ('success', 'partial', 'fail'))
               and assistance not in ('trace', 'lookup')
        ), scored as (
            select hanzi, max(occurred_at) as last_at,
                   sum(case when coalesce(rating = 1, result = 'fail') then 2
                            when coalesce(rating = 2, result = 'partial') then 1
                            else 0 end) as trouble
              from recent where n <= 5 group by hanzi
        )
        select hanzi from scored where trouble >= 2
         order by trouble desc, last_at desc, hanzi limit %(limit)s
        """,
        {"user": user_id, "limit": STRUGGLING_WORDS},
    )
    return [row["hanzi"] for row in await cur.fetchall()]


async def met_words(
    conn: AsyncConnection, user_id: str, limit: int, offset: int
) -> dict[str, Any]:
    """Every word practised, looked up, known or added by the learner, latest first.

    New cards that the review queue picked but never showed are left out.
    """
    cur = await conn.execute(
        f"""
        with met as (
            select hanzi, frequency_rank, occurred_at as at from ({_EVENTS}) events
            union all
            select w.hanzi, w.frequency_rank, coalesce(uw.last_review, uw.created_at)
              from public.user_words uw join public.words w on w.id = uw.word_id
             where uw.user_id = %(user)s
               and (uw.reps > 0 or uw.known or uw.added_from <> 'review')
        )
        select hanzi, count(*) over () as total from met group by hanzi
         order by max(at) desc, min(frequency_rank) nulls last, hanzi
         limit %(limit)s offset %(offset)s
        """,
        {"user": user_id, "limit": limit, "offset": offset},
    )
    rows = await cur.fetchall()
    return {"words": [row["hanzi"] for row in rows], "total": rows[0]["total"] if rows else 0}
