from __future__ import annotations

import asyncio
from decimal import Decimal

import pytest

from app.services.usage import (
    BudgetExceeded,
    Price,
    PriceUnknown,
    actual_cost,
    billing,
    input_token_bound,
)
from app.timeutil import utcnow


async def test_concurrent_requests_cannot_pass_the_cap_together(app, conn, user_id):
    meter = app.state.meter

    async def one():
        with billing(user_id, "chat"):
            return await meter.reserve(provider="p", model="m", amount=Decimal("0.02"))

    results = await asyncio.gather(*(one() for _ in range(20)), return_exceptions=True)
    granted = [r for r in results if not isinstance(r, Exception)]
    assert len(granted) == 7
    assert all(isinstance(r, BudgetExceeded) for r in results if isinstance(r, Exception))

    await asyncio.gather(*(meter.settle(granted[0], Decimal("0.001")) for _ in range(3)))
    assert (await meter.today(user_id))["used_usd"] == pytest.approx(0.121)


async def test_optional_work_stops_at_the_target(app, conn, user_id):
    meter = app.state.meter
    with billing(user_id, "idle"):
        await meter.reserve(provider="p", model="m", amount=Decimal("0.04"))
        with pytest.raises(BudgetExceeded):
            await meter.reserve(provider="p", model="m", amount=Decimal("0.02"))
    with billing(user_id, "chat"):
        await meter.reserve(provider="p", model="m", amount=Decimal("0.02"))


async def test_a_model_without_a_price_is_refused(app, conn, user_id, client):
    with pytest.raises(PriceUnknown):
        app.state.meter.price("some-new-model")


def test_cost_bounds():
    price = Price(Decimal(1), Decimal(2), Decimal("0.1"), Decimal("0.5"))
    sunday = utcnow().replace(year=2026, month=12, day=20, hour=2)
    monday = sunday.replace(day=21)
    usage = {"prompt_tokens": 1_000_000, "prompt_cache_hit_tokens": 500_000, "completion_tokens": 0}
    assert actual_cost(price, usage, monday) == Decimal("0.55")
    assert actual_cost(price, usage, sunday) == Decimal("0.275")
    assert input_token_bound([{"content": "月亮"}]) == 16 + 6
