import asyncio
from typing import get_args

from app.schemas import UserSettings
from app.services.rewards import catalog, cosmetics_in


def test_cosmetic_price_tiers():
    items = catalog(650)
    assert items["moonlight"]["price"] == 650
    assert items["room-fireflies"]["price"] == 400
    assert items["paper-bamboo"]["price"] == 150
    assert items["ink-indigo"]["price"] == 30
    assert all(item["price"] > 0 for item in items.values())


async def test_item_ownership_and_duplicate_taps(client, conn, user_id):
    await conn.execute(
        "insert into reward_ledger (user_id, ref_key, reason, coins) values (%s, 'gift', 'x', 30)",
        (user_id,),
    )
    assert (await client.post("/api/shop/ink-plum")).status_code == 409
    results = await asyncio.gather(*(client.post("/api/shop/ink-indigo") for _ in range(3)))
    assert all(response.status_code == 200 for response in results)
    shop = (await client.get("/api/shop")).json()
    assert shop["coins"] == 0
    assert [item["id"] for item in shop["items"] if item["owned"]] == ["ink-indigo"]


def test_every_choice_is_for_sale():
    defaults = UserSettings().model_dump()
    assert cosmetics_in(defaults) == set()
    for kind in ("outfit", "desk", "wall", "frame"):
        for choice in get_args(UserSettings.model_fields[kind].annotation):
            assert cosmetics_in({**defaults, kind: choice}) <= catalog(600).keys()


async def test_only_owned_cosmetics_can_be_worn(client, conn, user_id):
    async def wear(**settings):
        return await client.patch("/api/me", json={"settings": settings})

    for settings in ({"outfit": "hanfu"}, {"desk": "tiger"}, {"wall": "kite"}, {"frame": "koi"}):
        assert (await wear(**settings)).status_code == 409
    await conn.execute(
        "insert into unlocks (user_id, item_id) values (%s, 'hanfu'), (%s, 'desk-tiger')",
        (user_id, user_id),
    )
    worn = await wear(outfit="hanfu", desk="tiger")
    assert worn.status_code == 200, worn.text
    assert worn.json()["settings"]["desk"] == "tiger"
    assert (await wear(frame="koi")).json()["detail"] == "Koi frame is not unlocked yet"
    assert (await wear(desk="none", outfit="calligraphy")).status_code == 200
    assert (await wear(desk="anvil")).status_code == 422
