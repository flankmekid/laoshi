"""What a learner has done with each word, for the Study page.

This is a display convention. It never changes a schedule, the known flag or the level.
"""

from __future__ import annotations

import random
from datetime import timedelta
from typing import Any

from psycopg import AsyncConnection

from app.schemas import BAND_LABELS
from app.services.exercises import build_exercise, similar_words
from app.services.serializers import word_public
from app.timeutil import study_day_end, study_day_start, utcnow

# Hundredths of a word, so that a full band adds up to exactly 1.
WEIGHTS = {"tried": 10, "recalled": 35, "later": 65, "known": 100}
WARMUP_WORDS = 5

# One row per word with a graded attempt. A handwritten character only counts for the word
# that is exactly that character. Parameters: user, tz.
EVIDENCE = """
    select e.word_id,
           min(e.occurred_at) as first_at,
           max(e.occurred_at) as last_at,
           count(distinct (e.occurred_at at time zone %(tz)s)::date)
             filter (where e.result = 'success' and e.assistance = 'none') as days,
           min(e.occurred_at) filter (where e.result = 'success' and e.assistance = 'none')
             as first_recall,
           max(e.occurred_at) filter (where e.result = 'success' and e.assistance = 'none')
             as last_recall
      from public.skill_events e join public.words ew on ew.id = e.word_id
     where e.user_id = %(user)s
       and e.result in ('success', 'partial', 'fail')
       and e.assistance not in ('trace', 'lookup')
       and (e.skill <> 'handwriting' or e.character = ew.hanzi)
     group by e.word_id
"""


def fraction(counts: dict[str, int], total: int) -> float:
    return sum(counts[stage] * weight for stage, weight in WEIGHTS.items()) / (100 * total) if total else 0.0


async def study_bands(conn: AsyncConnection, user_id: str, tz: str) -> dict[str, Any]:
    """Every band with each word counted once, at its highest stage."""
    cur = await conn.execute(
        f"""
        with evidence as ({EVIDENCE}), mine as (
            select coalesce(v.word_id, uw.word_id) as word_id, coalesce(uw.known, false) as known,
                   coalesce(v.days, 0) as days,
                   coalesce(v.last_at >= %(start)s, false) as today,
                   coalesce(v.last_recall >= %(start)s, false) as recalled_today,
                   coalesce(v.last_recall >= %(start)s and v.first_recall < %(start)s, false) as again
              from evidence v
              full join (select * from public.user_words
                          where user_id = %(user)s and (reps > 0 or known)) uw
                on uw.word_id = v.word_id
        )
        select w.hsk_band as band, count(*) as total,
               count(*) filter (where m.known) as known,
               count(*) filter (where not m.known and m.days > 1) as later,
               count(*) filter (where not m.known and m.days = 1) as recalled,
               count(*) filter (where not m.known and m.days = 0) as tried,
               count(*) filter (where m.recalled_today) as recalled_today,
               count(*) filter (where m.today and not m.recalled_today) as practised_today,
               count(*) filter (where m.again) as again_today
          from public.words w left join mine m on m.word_id = w.id
         where w.hsk_band is not null group by w.hsk_band order by w.hsk_band
        """,
        {"user": user_id, "tz": tz, "start": study_day_start(utcnow(), tz)},
    )
    return {
        "weights": {stage: weight / 100 for stage, weight in WEIGHTS.items()},
        "bands": [
            {
                "band": row["band"],
                "label": BAND_LABELS[row["band"]],
                "total": row["total"],
                **{stage: row[stage] for stage in WEIGHTS},
                "fraction": fraction(row, row["total"]),
                "today": {
                    "recalled": row["recalled_today"],
                    "practised": row["practised_today"],
                    "again": row["again_today"],
                },
            }
            for row in await cur.fetchall()
        ],
    }


async def warmup(conn: AsyncConnection, user_id: str, tz: str, *, voice: bool) -> list[dict[str, Any]]:
    """A few of yesterday's words that no flashcard will ask for today."""
    now = utcnow()
    start = study_day_start(now, tz)
    cur = await conn.execute(
        f"""
        with evidence as ({EVIDENCE})
        select w.* from evidence v join public.words w on w.id = v.word_id
          left join public.user_words uw on uw.word_id = w.id and uw.user_id = %(user)s
         where v.last_at >= %(yesterday)s and v.last_at < %(start)s
           and (uw.id is null or uw.reps = 0 or uw.due >= %(end)s)
         order by v.days, v.last_at desc, w.id limit %(limit)s
        """,
        {
            "user": user_id, "tz": tz, "start": start, "end": study_day_end(now, tz),
            "yesterday": study_day_start(start - timedelta(hours=1), tz), "limit": WARMUP_WORDS,
        },
    )
    words = [word_public(row) for row in await cur.fetchall()]
    if not words:
        return []
    skills = ["meaning", "context", "listening"] if voice else ["meaning", "context"]
    others = await similar_words(conn, words)
    exercises = []
    for index, word in enumerate(words):
        exercise = build_exercise(skills[index % len(skills)], word, others, random.Random())
        # Every warm-up answer is checked, so a word without an example asks for its meaning.
        exercises.append(
            exercise if "options" in exercise
            else build_exercise("meaning", word, others, random.Random())
        )
    return exercises
