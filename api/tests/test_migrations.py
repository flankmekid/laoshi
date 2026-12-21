"""Upgrade a database that already holds V1 data."""

from __future__ import annotations

import shutil
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row

from app.config import ROOT
from app.migrate import apply_migrations
from app.services.rewards import totals, unlocked
from tests import localdb

MIGRATIONS = ROOT / "supabase" / "migrations"


def test_v1_data_survives_the_upgrade(postgres, tmp_path):
    uri = localdb.create_database(postgres, "laoshi_upgrade")
    old = tmp_path / "old"
    old.mkdir()
    for file in MIGRATIONS.glob("*.sql"):
        if file.name < "0010":
            shutil.copy(file, old)
    apply_migrations(uri, old)

    user = str(uuid4())
    with psycopg.connect(uri, autocommit=True, row_factory=dict_row) as conn:
        conn.execute("set search_path to public, extensions")
        conn.execute("insert into auth.users (id, email) values (%s, 'old@example.com')", (user,))
        conn.execute(
            "update characters set name = 'Wang', personality = 'Dry', "
            "avatar_parts = '{\"hair\": \"long\"}' where user_id = %s",
            (user,),
        )
        word = conn.execute(
            "insert into words (hanzi, pinyin, pinyin_plain, meanings, source) "
            "values ('月亮', 'yuèliang', 'yueliang', '[\"moon\"]', 'hsk') returning id"
        ).fetchone()["id"]
        card = conn.execute(
            "insert into user_words (user_id, word_id, reps, stability, state) "
            "values (%s, %s, 5, 12.5, 2) returning id",
            (user, word),
        ).fetchone()["id"]
        conn.execute(
            "insert into review_logs (user_id, user_word_id, rating, reviewed_at) "
            "values (%s, %s, 3, now()), (%s, %s, 1, now())",
            (user, card, user, card),
        )
        chat = conn.execute(
            "insert into sessions (user_id, kind, topic, meta) "
            "values (%s, 'chat', 'food', '{\"scenario\": {\"title\": \"x\"}}') returning id",
            (user,),
        ).fetchone()["id"]
        conn.execute(
            "insert into messages (user_id, session_id, role, text) values (%s, %s, 'user', '你好')",
            (user, chat),
        )
        conn.execute(
            "insert into memories (user_id, kind, content, importance) "
            "values (%s, 'fact', 'Likes tea', 3)",
            (user,),
        )

    applied = apply_migrations(uri, MIGRATIONS)
    assert [name[:4] for name in applied] == ["0010", "0011", "0012", "0013", "0014", "0015", "0016", "0017", "0018", "0019"]
    assert apply_migrations(uri, MIGRATIONS) == []

    with psycopg.connect(uri, autocommit=True, row_factory=dict_row) as conn:
        one = lambda sql: conn.execute(sql).fetchone()  # noqa: E731
        character = one("select name, personality, avatar_parts from public.characters")
        assert (character["name"], character["personality"]) == ("Wang", "Dry")
        assert character["avatar_parts"] == {"hair": "long", "renderer": "rig"}
        kept = one("select reps, stability, version from public.user_words")
        assert kept == {"reps": 5, "stability": 12.5, "version": 0}
        events = conn.execute(
            "select skill, result, rating from public.skill_events order by rating"
        ).fetchall()
        assert [(e["skill"], e["result"]) for e in events] == [
            ("recognition", "fail"), ("recognition", "success"),
        ]
        assert one("select mode from public.sessions")["mode"] == "roleplay"
        memory = one("select status, attribution from public.memories")
        assert memory == {"status": "active", "attribution": "legacy"}

        # Running the backfill twice changes nothing.
        conn.execute("set search_path to public, extensions")
        for name in applied:
            conn.execute((MIGRATIONS / name).read_text(encoding="utf-8"))
        assert one("select count(*) as n from public.skill_events")["n"] == 2

        newcomer = str(uuid4())
        conn.execute("insert into auth.users (id, email) values (%s, 'new@example.com')", (newcomer,))
        names = conn.execute("select name from public.characters order by name").fetchall()
        assert {row["name"] for row in names} == {"Wang", "林月"}


async def test_retired_desk_items_are_refunded_once(conn, user_id):
    await conn.execute(
        "insert into reward_ledger (user_id, ref_key, reason, coins) "
        "values (%s, 'gift', 'x', 500), (%s, 'buy:desk-cat', 'x', -250), (%s, 'buy:desk-bonsai', 'x', -160)",
        (user_id, user_id, user_id),
    )
    await conn.execute(
        "insert into unlocks (user_id, item_id) values (%s, 'desk-cat'), (%s, 'desk-bonsai')",
        (user_id, user_id),
    )
    await conn.execute(
        "update profiles set settings = '{\"desk\": \"cat\", \"theme\": \"dark\"}' where user_id = %s",
        (user_id,),
    )
    for _ in range(2):
        await conn.execute((MIGRATIONS / "0017_new_desk_items.sql").read_text(encoding="utf-8"))
    assert (await totals(conn, user_id))["coins"] == 340
    assert await unlocked(conn, user_id) == ["desk-bonsai"]
    cur = await conn.execute("select settings from profiles where user_id = %s", (user_id,))
    assert (await cur.fetchone())["settings"] == {"desk": "none", "theme": "dark"}
