from itertools import count

from app.services import idle


def writer(size=None):
    """A model that never writes the same line twice, or stops after ``size`` lines a call."""
    numbers = count()

    def reply(system, body):
        return {"lines": [
            {"text": f"Tea number {next(numbers)}?", "translation": "Tea?", "expression": "happy"}
            for _ in range(size or idle.INITIAL_BATCH)
        ]}

    return reply


async def lines(client, times):
    out = []
    for _ in range(times):
        response = await client.get("/api/idle-lines/next")
        assert response.status_code == 200
        out.append(response.json()["line"]["text"])
    return out


async def age(conn, user_id):
    """Make the pool look like yesterday's, heavily used one."""
    idle._asked.clear()
    await conn.execute(
        "update idle_lines set created_at = created_at - interval '1 day', used_count = 200 "
        "where user_id = %s", (user_id,)
    )


async def test_every_line_is_said_before_one_repeats(client, model):
    model.reply = writer()
    said = await lines(client, 2 * idle.INITIAL_BATCH)
    assert len(set(said[:idle.INITIAL_BATCH])) == idle.INITIAL_BATCH
    assert said[:idle.INITIAL_BATCH] == said[idle.INITIAL_BATCH:]
    assert len(model.requests) == 1


async def test_new_lines_join_the_rotation_instead_of_taking_over(client, model, conn, user_id):
    model.reply = writer()
    first = set(await lines(client, idle.INITIAL_BATCH))
    await age(conn, user_id)
    model.reply = lambda system, body: {"lines": [
        {"text": f"Rain {i}?", "translation": "Rain?", "expression": "happy"} for i in range(4)
    ]}
    said = await lines(client, 4 + idle.INITIAL_BATCH)
    assert all(text.startswith("Rain") for text in said[:4])
    assert set(said[4:]) == first
    assert "Tea number 0?" in model.requests[-1]["messages"][0]["content"]


async def test_a_short_pool_fills_up_and_stays_within_its_limit(client, model, conn, user_id):
    model.reply = writer(3)
    await lines(client, 5)
    assert len(model.requests) == 1, "polling alone never asks again"
    await conn.execute("update idle_lines set text = 'Old ' || id where user_id = %s", (user_id,))
    model.reply = writer(40)
    idle._asked.clear()
    await lines(client, 1)
    assert len(model.requests) == 2
    cur = await conn.execute("select count(*) as n from idle_lines where user_id = %s", (user_id,))
    assert (await cur.fetchone())["n"] == idle.POOL_MAX


async def test_a_failed_refresh_keeps_the_old_lines(client, model, conn, user_id):
    model.reply = writer()
    first = set(await lines(client, idle.INITIAL_BATCH))
    await age(conn, user_id)
    model.reply = lambda system, body: {"nonsense": True}
    assert set(await lines(client, 3)) <= first
