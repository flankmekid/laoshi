"""Reward eligibility is based on saved work, even across retries and devices."""

import asyncio
from datetime import timedelta

from app.services.content import lessons
from app.timeutil import study_day_start, utcnow
from tests.test_learning import event, sync


async def test_claim_all_racing_individual_claims_preserves_old_payouts(client, conn, user_id):
    await conn.execute(
        "insert into reward_ledger (user_id, ref_key, reason, coins) "
        "values (%s, 'achievement:first-review', 'old payout', 10)", (user_id,)
    )
    await conn.execute(
        "insert into skill_events (user_id, event_id, skill, source, result, character) "
        "values (%s, gen_random_uuid(), 'handwriting', 'ink', 'success', '好')", (user_id,)
    )
    state = (await client.get("/api/progress")).json()
    items = {q["id"]: q for q in state["achievements"]}
    assert items["first-review"]["claimed"] is True
    assert items["first-ink"]["done"] and not items["first-ink"]["claimed"]
    assert state["coins"] == 10
    assert (await client.post("/api/achievements/unknown/claim")).status_code == 404
    assert not (await client.post("/api/achievements/ink-30/claim")).json()["claimed"]
    replies = await asyncio.gather(*(
        client.post(f"/api/achievements/{target}/claim") for target in ("first-ink", "all", "all")
    ))
    assert [key for reply in replies for key in reply.json()["claimed"]] == ["first-ink"]
    assert (await client.get("/api/progress")).json()["coins"] == 20
    assert not (await client.post("/api/achievements/all/claim")).json()["claimed"]


async def test_roleplay_retry_counts_once_skipping_does_not(client):
    lesson = lessons()["introductions"]
    index = next(i for i, step in enumerate(lesson["steps"]) if step["kind"] == "roleplay")
    data = {"lesson_id": lesson["id"], "step": index, "step_id": "roleplay", "status": "started"}
    await sync(client, event(lesson=data))
    assert (await client.get("/api/progress")).json()["scenes"] == 0
    attempt = event(lesson={**data, "results": {"roleplay": False}})
    await sync(client, attempt, attempt)
    payout = {"title": lesson["title"], "coins": 10, "xp": 0}
    for expected in ([payout], []):
        state = (await client.get("/api/progress")).json()
        assert state["receipt"] == expected
        assert state["scenes"] == 1
        assert state["coins"] == 10


async def test_practice_and_topic_bonuses_need_real_attempts(client, conn, user_id):
    start = study_day_start(utcnow(), "Europe/Bucharest")
    word_id = (await (await conn.execute("select id from words limit 1")).fetchone())["id"]
    for when, skill, result in (
        (start - timedelta(hours=2), "meaning", "success"),
        (start - timedelta(hours=1), "listening", "fail"),
        (start, "meaning", "success"),
        (start, "listening", "exposure"),
    ):
        await conn.execute(
            "insert into skill_events (user_id, event_id, skill, source, result, word_id, occurred_at) "
            "values (%s, gen_random_uuid(), %s, 'lesson', %s, %s, %s)",
            (user_id, skill, result, word_id, when),
        )
    # The listening failure yesterday is a different exercise for today's meaning attempt.
    state = (await client.get("/api/progress")).json()
    assert state["coins"] == 5
    await conn.execute(
        "insert into skill_events (user_id, event_id, skill, source, result, word_id) "
        "values (%s, gen_random_uuid(), 'listening', 'lesson', 'success', %s)", (user_id, word_id)
    )
    for topic, role in (("Songs", "user"), ("songs", "user"), ("Food", "user"), ("Art", "assistant")):
        await conn.execute(
            "with s as (insert into sessions (user_id, kind, topic) values (%s,'chat',%s) "
            "returning id, user_id) insert into messages (user_id, session_id, role, text) "
            "select user_id, id, %s, 'Hello' from s", (user_id, topic, role),
        )
    state = (await client.get("/api/progress")).json()
    assert state["coins"] == 15  # reuse, retry and 3 user messages
    assert next(q for q in state["weekly"] if q["id"] == "subjects")["progress"] == 2
    await conn.execute(
        "insert into messages (user_id, session_id, role, text) "
        "select user_id, id, 'user', 'Hello' from sessions where user_id = %s and topic = 'Art'",
        (user_id,),
    )
    for _ in range(2):
        assert (await client.get("/api/progress")).json()["coins"] == 35
