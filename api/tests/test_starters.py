import json
from decimal import Decimal

from app.services.starters import AUTHORED, CATALOG
from tests.conftest import add_user, client_for


async def suggest(client, **options):
    response = await client.post("/api/starters/suggest", json=options)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "private, no-store"
    return response.json()["items"]


async def test_catalog_rotation_and_open(client, model):
    topics = (await client.get("/api/starters/catalog")).json()["topics"]
    assert len(topics) == 24 and len({topic["group"] for topic in topics}) == 6
    assert len(AUTHORED) == len({q["zh"] for q in AUTHORED.values()}) == 72
    first = await suggest(client)
    assert len(first) == 3
    recent = [item["subject"] for item in first]
    next_page = await suggest(client, hidden=["pets"], recent=recent)
    assert all(item["subject"] not in [*recent, "pets"] for item in next_page)
    assert not model.requests
    assert (await client.get("/api/chats")).json()["chats"] == []
    response = await client.post("/api/starters/open", json={"id": first[0]["id"]})
    assert response.status_code == 201
    data = (await client.get("/api/sessions/" + response.json()["id"])).json()
    assert data["session"]["meta"]["character_id"]
    assert data["session"]["meta"]["starter_subject"] == first[0]["subject"]
    assert data["session"]["mode"] == "free"
    assert data["messages"][0]["text"] == first[0]["zh"]
    assert data["messages"][0]["translation"] == first[0]["en"]
    assert data["messages"][0]["tokens"]


async def test_private_generation_expires_on_memory_change(client, model, app, conn, user_id):
    await conn.execute(
        "insert into memories (user_id,kind,content,attribution) "
        "values (%s,'preference','Loves songs by Secret Artist','learner')", (user_id,)
    )
    def reply(system, body):
        prompts = json.loads(body["messages"][1]["content"])
        return {"items": [
            {"subject": topic["subject"], "zh": f"今天第{i}首歌好听吗？",
             "en": f"Do you like song {i}?", "reply": "好听。"}
            for i, topic in enumerate(prompts)
        ]}
    model.reply = reply
    items = await suggest(client, refresh=True)
    assert items[0]["subject"] == "songs"
    assert items[0]["id"] not in AUTHORED and items[2]["id"] in AUTHORED
    assert "Secret Artist" not in json.dumps(model.requests)
    await suggest(client, refresh=True, recent=[item["subject"] for item in items])
    assert len(model.requests) == 1
    body = {"id": items[0]["id"]}
    async with client_for(app, await add_user(conn)) as other:
        assert (await other.post("/api/starters/open", json=body)).status_code == 409
    await conn.execute("delete from memories where user_id = %s", (user_id,))
    assert (await client.post("/api/starters/open", json=body)).status_code == 409
    await client.get("/api/me")
    items = await suggest(client, refresh=True)
    await conn.execute(
        "update profiles set settings = settings || '{\"memory_enabled\":false}' where user_id = %s",
        (user_id,)
    )
    assert (await client.post("/api/starters/open", json={"id": items[0]["id"]})).status_code == 409


async def test_optional_budget_and_no_llm(client, app, model):
    app.state.meter.target = Decimal(0)
    items = await suggest(client, refresh=True, hidden=[t["subject"] for t in CATALOG[:22]])
    assert len(items) == 2 and all(q["id"] in AUTHORED for q in items)
    assert not model.requests
    app.state.meter.cap = Decimal(0)
    assert (await client.post("/api/starters/open", json={"id": items[0]["id"]})).status_code == 429
    assert (await client.get("/api/chats")).json()["chats"] == []
