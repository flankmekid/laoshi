"""Database-backed HSK progress queries."""

from __future__ import annotations

from typing import Any

from psycopg import AsyncConnection

from app.schemas import BAND_LABELS, MAX_BAND
from app.services.estimate import Estimate, TestSignal, compute_estimate


async def compute_user_estimate(conn: AsyncConnection, user_id: str) -> Estimate:
    cur = await conn.execute(
        "select hsk_band, count(*) as total from public.words "
        "where hsk_band is not null group by hsk_band"
    )
    totals = {row["hsk_band"]: row["total"] for row in await cur.fetchall()}

    cur = await conn.execute(
        "select w.hsk_band, count(*) as known "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.known and w.hsk_band is not null "
        "group by w.hsk_band",
        (user_id,),
    )
    known = {row["hsk_band"]: row["known"] for row in await cur.fetchall()}

    cur = await conn.execute(
        "select w.hsk_band, count(*) as learning "
        "from public.user_words uw join public.words w on w.id = uw.word_id "
        "where uw.user_id = %s and uw.reps > 0 and not uw.known and w.hsk_band is not null "
        "group by w.hsk_band",
        (user_id,),
    )
    learning = {row["hsk_band"]: row["learning"] for row in await cur.fetchall()}

    cur = await conn.execute(
        "select t.hsk_band as band, r.passed, r.created_at, r.id "
        "from public.test_results r join public.tests t on t.id = r.test_id "
        "where r.user_id = %s order by r.created_at, r.id",
        (user_id,),
    )
    tests = [
        TestSignal(
            band=row["band"],
            passed=row["passed"],
            created_at=row["created_at"],
            id=row["id"],
        )
        for row in await cur.fetchall()
    ]
    return compute_estimate(totals, known, tests, learning)


def estimate_payload(estimate: Estimate) -> dict[str, Any]:
    return {
        "level": estimate.level,
        "label": estimate.label,
        "progress": round(estimate.progress, 4),
        "only_chinese": estimate.only_chinese,
        "bands": [
            {
                "band": stat.band,
                "label": BAND_LABELS.get(stat.band, str(stat.band)),
                "total": stat.total,
                "known": stat.known,
                "learning": stat.learning,
                "coverage": round(stat.coverage, 4),
            }
            for stat in estimate.bands[:MAX_BAND]
        ],
    }
