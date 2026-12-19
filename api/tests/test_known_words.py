from tests.conftest import add_user


async def test_known_list_is_private_searchable_and_paginated(client, conn, user_id):
    other = await add_user(conn)
    rows = await (await conn.execute("select id, hanzi from words order by id limit 4")).fetchall()
    for i, row in enumerate(rows):
        await conn.execute(
            "insert into user_words (user_id, word_id, stability, last_rating) values (%s,%s,%s,3)",
            (other if i == 3 else user_id, row["id"], 1 if i == 2 else 100),
        )
    pages = [(await client.get(f"/api/words?known=true&limit=1&offset={i}")).json() for i in range(2)]
    assert all(page["total"] == 2 for page in pages)
    assert {page["items"][0]["id"] for page in pages} == {row["id"] for row in rows[:2]}
    matches = await client.get("/api/words", params={"known": True, "q": rows[0]["hanzi"]})
    assert matches.json()["items"][0]["id"] == rows[0]["id"]
