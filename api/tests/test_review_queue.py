"""DB-backed contract test for the review queue.

It runs against the Postgres in DATABASE_URL and rolls everything back, so it
never leaves a test card, review log or user behind. Without a database it is
skipped. psycopg's async mode needs a selector event loop on Windows.
"""

from __future__ import annotations

import asyncio
import json
import sys
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from psycopg.rows import dict_row

from app.auth import AuthUser
from app.config import Settings
from app.routes.review import review_answer, review_queue
from app.schemas import ReviewAnswerIn
from app.services.review_queue import build_queue
from app.services.store import settings_from_profile
from app.timeutil import utcnow


async def _scenario() -> None:
    settings = Settings()
    if not settings.database_url:
        pytest.skip("DATABASE_URL is not configured")
    try:
        conn = await psycopg.AsyncConnection.connect(
            settings.database_url, row_factory=dict_row
        )
    except Exception as exc:  # pragma: no cover - depends on the environment
        pytest.skip(f"Postgres is not reachable: {exc}")

    user_id = str(uuid4())
    email = f"review-test-{user_id}@example.com"
    try:
        # No conn.transaction() wrapper here: these statements stay in the
        # implicit transaction and the finally block rolls all of them back.
        await conn.execute(
            "insert into auth.users (id, aud, role, email, created_at, updated_at) "
            "values (%s, 'authenticated', 'authenticated', %s, now(), now())",
            (user_id, email),
        )
        await conn.execute(
            "update public.profiles set settings = settings || %s::jsonb where user_id = %s",
            (
                json.dumps({"new_words_per_day": 5, "learning_steps": "1m 10m"}),
                user_id,
            ),
        )
        cur = await conn.execute(
            "select settings from public.profiles where user_id = %s", (user_id,)
        )
        profile = await cur.fetchone()
        assert profile is not None
        user_settings = settings_from_profile(profile)
        request = SimpleNamespace(
            app=SimpleNamespace(
                state=SimpleNamespace(
                    settings=SimpleNamespace(laoshi_tz=settings.laoshi_tz)
                )
            )
        )

        now = utcnow()
        initial = await review_queue(request, AuthUser(id=user_id, email=email), conn)
        assert len(initial["new"]) == 5
        assert initial["due"] == []
        assert initial["learning_later"]["count"] == 0
        assert all(
            set(item["intervals"]) == {"1", "2", "3", "4"} for item in initial["new"]
        )
        assert initial["new"][0]["intervals"]["1"] == 60
        assert initial["new"][0]["intervals"]["3"] == 600

        user = AuthUser(id=user_id, email=email)
        # Exactly the reported sitting: four Hard and one Good.
        for item, rating in zip(initial["new"], [2, 2, 2, 2, 3], strict=True):
            response = await review_answer(
                ReviewAnswerIn(user_word_id=item["user_word_id"], rating=rating),
                request,
                user,
                conn,
            )
            assert response["state"] in (1, 2, 3)
            assert response["due"] > now

        # Every grade saved its log row and updated the card.
        cur = await conn.execute(
            "select count(*) as n from public.review_logs where user_id = %s", (user_id,)
        )
        assert (await cur.fetchone())["n"] == 5
        cur = await conn.execute(
            "select count(*) as n from public.user_words "
            "where user_id = %s and reps = 1 and last_rating is not null",
            (user_id,),
        )
        assert (await cur.fetchone())["n"] == 5

        # Reload immediately: the queue is empty; all five are learning later.
        reloaded = await review_queue(request, user, conn)
        assert reloaded["due"] == []
        assert reloaded["new"] == []
        assert reloaded["learning_later"]["count"] == 5
        assert reloaded["learning_later"]["next_due"] is not None
        assert reloaded["learning_later"]["next_in_seconds"] > 0

        # Six minutes later the four Hard cards are due again, the Good one is
        # still in its 10 minute step, and only due cards enter the queue.
        later = now + timedelta(minutes=6)
        again = await build_queue(conn, user_id, user_settings, later, settings.laoshi_tz)
        assert len(again.due) == 4
        assert all(item["due"] <= later for item in again.due)
        assert {item["last_rating"] for item in again.due} == {2}
        assert again.learning_later_count == 1
    finally:
        await conn.rollback()
        await conn.close()


def test_grading_every_card_only_leaves_due_cards_in_the_reloaded_queue():
    policy = asyncio.get_event_loop_policy()
    try:
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(_scenario())
    finally:
        asyncio.set_event_loop_policy(policy)
