import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from app.schemas import MemoryItem
from app.services.extraction import extract_session, is_idle, unique_memories
from app.services.store import retrieve_memories
from app.services.usage import billing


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


async def seed_chat(conn, user_id: str, *lines: tuple[str, str]) -> tuple[str, list[int]]:
    cur = await conn.execute(
        "insert into sessions (user_id, kind) values (%s, 'chat') returning id", (user_id,)
    )
    session_id = str((await cur.fetchone())["id"])
    ids = []
    for role, text in lines:
        cur = await conn.execute(
            "insert into messages (user_id, session_id, role, text, created_at) "
            "values (%s, %s, %s, %s, now() - interval '1 hour') returning id",
            (user_id, session_id, role, text),
        )
        ids.append((await cur.fetchone())["id"])
    return session_id, ids


def fact(content: str, *sources: int, **extra) -> dict:
    return {"kind": "fact", "content": content, "importance": 3, "sources": list(sources), **extra}


async def extract(app, conn, user_id: str, session_id: str, **options):
    with billing(user_id, "extraction"):
        return await extract_session(
            conn, llm=app.state.llm, embedder=app.state.embedder, user_id=user_id,
            session_id=session_id, **options,
        )


async def test_only_the_learners_own_messages_become_facts(app, client, conn, user_id, model):
    session_id, (mine, hers, sick) = await seed_chat(
        conn, user_id, ("user", "I play the guitar"), ("assistant", "I have a cat"),
        ("user", "I was diagnosed with asthma"),
    )
    model.reply = lambda system, body: {
        "memories": [
            fact("Plays the guitar", mine),
            fact("Has a cat", hers),
            fact("No source at all"),
            fact("Was diagnosed with asthma", sick),
        ],
        "mistakes": [
            {"category": "grammar", "example": "I have a cat", "correction": "x", "source": hers}
        ],
        "summary": "",
    }
    run = await extract(app, conn, user_id, session_id)
    assert run.memories_saved == 2
    saved = {m["content"]: m for m in (await client.get("/api/memories")).json()["memories"]}
    assert saved["Plays the guitar"]["status"] == "active"
    assert saved["Plays the guitar"]["source_text"] == "I play the guitar"
    assert saved["Was diagnosed with asthma"]["status"] == "pending"
    recalled = await retrieve_memories(conn, user_id, app.state.embedder, "asthma")
    assert [m["content"] for m in recalled] == ["Plays the guitar"]

    pending = saved["Was diagnosed with asthma"]["id"]
    await client.patch(f"/api/memories/{pending}", json={"approve": True})
    recalled = await retrieve_memories(conn, user_id, app.state.embedder, "asthma")
    assert len(recalled) == 2
    await client.patch("/api/me", json={"settings": {"memory_enabled": False}})
    assert await retrieve_memories(conn, user_id, app.state.embedder, "asthma") == []


async def test_a_chat_deleted_during_extraction_stays_forgotten(app, client, conn, user_id, model):
    session_id, (mine,) = await seed_chat(conn, user_id, ("user", "I play the guitar"))
    model.reply = lambda system, body: {"memories": [fact("Plays the guitar", mine)]}
    model.delay = 0.2
    running = asyncio.create_task(extract(app, conn, user_id, session_id))
    await asyncio.sleep(0.1)
    deleted = await client.delete(f"/api/sessions/{session_id}", params={"forget": True})
    assert deleted.status_code == 200
    assert (await running).memories_saved == 0
    assert (await client.get("/api/memories")).json()["memories"] == []


async def test_a_forgotten_fact_does_not_come_back(app, client, conn, user_id, model):
    session_id, (mine,) = await seed_chat(conn, user_id, ("user", "I play the guitar"))
    model.reply = lambda system, body: {"memories": [fact("Plays the guitar", mine)]}
    await extract(app, conn, user_id, session_id)
    memory = (await client.get("/api/memories")).json()["memories"][0]
    assert (await client.delete(f"/api/memories/{memory['id']}")).status_code == 204
    await conn.execute(
        "update sessions set last_extracted_message_id = null where id = %s", (session_id,)
    )
    await extract(app, conn, user_id, session_id)
    assert (await client.get("/api/memories")).json()["memories"] == []


async def test_deleting_a_chat_can_keep_what_was_learned(app, client, conn, user_id, model):
    session_id, (mine,) = await seed_chat(conn, user_id, ("user", "I play the guitar"))
    model.reply = lambda system, body: {"memories": [fact("Plays the guitar", mine)]}
    await extract(app, conn, user_id, session_id)
    await client.delete(f"/api/sessions/{session_id}")
    memories = (await client.get("/api/memories")).json()["memories"]
    assert [(m["content"], m["session_id"]) for m in memories] == [("Plays the guitar", None)]


async def test_a_crash_repeats_one_chunk_at_most(app, conn, user_id, model):
    session_id, ids = await seed_chat(
        conn, user_id, *(("user", f"{n} " + "long " * 2000) for n in range(3))
    )
    calls = []

    def reply(system: str, body: dict) -> dict:
        calls.append(body["messages"][1]["content"][:8])
        if len(calls) == 2:
            raise httpx.ReadError("gone")
        return {"memories": []}

    model.reply = reply
    try:
        await extract(app, conn, user_id, session_id)
    except Exception:  # noqa: BLE001
        pass
    cur = await conn.execute(
        "select last_extracted_message_id as at from sessions where id = %s", (session_id,)
    )
    assert (await cur.fetchone())["at"] >= ids[0]
    await extract(app, conn, user_id, session_id)
    cur = await conn.execute(
        "select last_extracted_message_id as at from sessions where id = %s", (session_id,)
    )
    assert (await cur.fetchone())["at"] == ids[-1]


async def test_messages_sent_while_memory_is_off_are_never_read(app, conn, user_id, model):
    session_id, _ = await seed_chat(conn, user_id, ("user", "I play the guitar"))
    await extract(app, conn, user_id, session_id, memory_enabled=False)
    await extract(app, conn, user_id, session_id)
    assert model.requests == []
