"""Daily spending cap for metered providers.

Every paid request reserves its worst case before dispatch and settles the real
cost after. The reservation is one conditional UPDATE, so concurrent requests
cannot pass the cap together. A reservation that never settles keeps counting.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_UP, Decimal
from typing import Any

from psycopg_pool import AsyncConnectionPool

from app.timeutil import study_day, utcnow

MICRO = Decimal("0.000001")
# DeepSeek documents an upper bound of 1024 tokens per image.
IMAGE_TOKENS = 1100
MESSAGE_OVERHEAD_TOKENS = 16

# Nice-to-have work stops at the daily target and leaves the rest for the learner.
OPTIONAL_PURPOSES = frozenset({"idle", "teacher_thread", "title", "starters"})


class BudgetExceeded(RuntimeError):
    """The daily cap would be passed. The request was not sent."""


class PriceUnknown(RuntimeError):
    """No verified price exists for this model, so its cost cannot be bounded."""


@dataclass(frozen=True)
class Price:
    """USD per million tokens at the peak rate."""

    input: Decimal
    output: Decimal
    cached_input: Decimal
    off_peak: Decimal = Decimal(1)


_FLASH = Price(Decimal("0.30"), Decimal("1.20"), Decimal("0.006"), Decimal("0.5"))
# Verified 2026-12-19 at https://api-docs.deepseek.com/quick_start/pricing
DEFAULT_PRICES: dict[str, Price] = {
    "deepseek-flash": _FLASH,
    "deepseek-v4-flash": _FLASH,
    "deepseek-v4-pro": Price(
        Decimal("1.32"), Decimal("3.96"), Decimal("0.044"), Decimal("0.5")
    ),
}
# Verified 2026-12-19 at https://api-docs.deepseek.com/guides/search/
SEARCH_REQUEST_USD = Decimal("0.00075")


def load_prices(extra_json: str = "") -> dict[str, Price]:
    """Default prices plus MODEL_PRICES_JSON: {"model": {"input": 0.8, "output": 3.2}}."""
    prices = dict(DEFAULT_PRICES)
    for model, entry in json.loads(extra_json or "{}").items():
        rate = Decimal(str(entry["input"]))
        prices[model] = Price(rate, Decimal(str(entry["output"])), rate)
    return prices


def is_peak(now: datetime) -> bool:
    """DeepSeek peak hours. Chinese holidays are treated as peak, the dearer reading."""
    utc = now.astimezone(timezone.utc)
    return utc.weekday() < 5 and (1 <= utc.hour < 4 or 6 <= utc.hour < 10)


def _usd(value: Decimal) -> Decimal:
    return value.quantize(MICRO, rounding=ROUND_UP)


def input_token_bound(messages: list[dict[str, Any]]) -> int:
    """A UTF-8 byte is never more than one token, so bytes bound the text."""
    total = 0
    for message in messages:
        total += MESSAGE_OVERHEAD_TOKENS
        content = message.get("content")
        parts = content if isinstance(content, list) else [{"type": "text", "text": content}]
        for part in parts:
            if part.get("type") == "image_url":
                total += IMAGE_TOKENS
            else:
                total += len(str(part.get("text") or "").encode("utf-8"))
    return total


def worst_case(price: Price, messages: list[dict[str, Any]], max_tokens: int) -> Decimal:
    return _usd(
        (price.input * input_token_bound(messages) + price.output * max_tokens) / 1_000_000
    )


def actual_cost(price: Price, usage: dict[str, Any], now: datetime) -> Decimal:
    prompt = int(usage.get("prompt_tokens") or 0)
    cached = min(prompt, int(usage.get("prompt_cache_hit_tokens") or 0))
    output = int(usage.get("completion_tokens") or 0)
    rate = Decimal(1) if is_peak(now) else price.off_peak
    cost = price.input * (prompt - cached) + price.cached_input * cached + price.output * output
    return _usd(cost * rate / 1_000_000)


_billing: ContextVar[tuple[str, str] | None] = ContextVar("laoshi_billing", default=None)


def bill_to(user_id: str, purpose: str = "chat") -> None:
    """Charge metered work in this request or task to one user."""
    _billing.set((user_id, purpose))


@contextmanager
def billing(user_id: str, purpose: str) -> Iterator[None]:
    token = _billing.set((user_id, purpose))
    try:
        yield
    finally:
        _billing.reset(token)


@contextmanager
def purpose(name: str) -> Iterator[None]:
    """Relabel work inside a request that already has a paying user."""
    current = _billing.get()
    token = _billing.set((current[0], name) if current else None)
    try:
        yield
    finally:
        _billing.reset(token)


@dataclass(frozen=True)
class Reservation:
    id: str
    user_id: str
    day: Any
    amount: Decimal


class Meter:
    def __init__(
        self,
        pool: AsyncConnectionPool,
        *,
        tz: str,
        cap_usd: float = 0.15,
        target_usd: float = 0.05,
        prices: dict[str, Price] | None = None,
    ) -> None:
        self._pool = pool
        self._tz = tz
        self.cap = Decimal(str(cap_usd))
        self.target = Decimal(str(target_usd))
        self._prices = prices or DEFAULT_PRICES

    def price(self, model: str) -> Price:
        try:
            return self._prices[model]
        except KeyError:
            raise PriceUnknown(
                f"no verified price for model {model!r}; add it to MODEL_PRICES_JSON"
            ) from None

    async def reserve(self, *, provider: str, model: str, amount: Decimal) -> Reservation:
        current = _billing.get()
        if current is None:
            raise RuntimeError("metered request without a paying user")
        user_id, label = current
        limit = min(self.cap, self.target) if label in OPTIONAL_PURPOSES else self.cap
        amount = _usd(amount)
        day = study_day(utcnow(), self._tz)
        async with self._pool.connection() as conn, conn.transaction():
            await conn.execute(
                "insert into public.usage_days (user_id, day) values (%s, %s) "
                "on conflict (user_id, day) do nothing",
                (user_id, day),
            )
            cur = await conn.execute(
                "update public.usage_days set reserved_usd = reserved_usd + %s "
                "where user_id = %s and day = %s "
                "and spent_usd + reserved_usd + %s <= %s returning 1",
                (amount, user_id, day, amount, limit),
            )
            if await cur.fetchone() is None:
                raise BudgetExceeded("Today's AI budget is used up. Practice without AI still works.")
            cur = await conn.execute(
                "insert into public.usage_ledger "
                "(user_id, day, purpose, provider, model, reserved_usd) "
                "values (%s, %s, %s, %s, %s, %s) returning id",
                (user_id, day, label, provider, model, amount),
            )
            row = await cur.fetchone()
        return Reservation(id=str(row["id"]), user_id=user_id, day=day, amount=amount)

    async def settle(
        self, reservation: Reservation, actual: Decimal, detail: dict[str, Any] | None = None
    ) -> None:
        """Replace a reservation with the real cost. A second call changes nothing."""
        async with self._pool.connection() as conn, conn.transaction():
            cur = await conn.execute(
                "update public.usage_ledger set actual_usd = %s, detail = %s::jsonb, "
                "settled_at = now() where id = %s and settled_at is null returning 1",
                (actual, json.dumps(detail or {}), reservation.id),
            )
            if await cur.fetchone() is None:
                return
            await conn.execute(
                "update public.usage_days set reserved_usd = reserved_usd - %s, "
                "spent_usd = spent_usd + %s where user_id = %s and day = %s",
                (reservation.amount, actual, reservation.user_id, reservation.day),
            )

    async def today(self, user_id: str) -> dict[str, Any]:
        async with self._pool.connection() as conn:
            cur = await conn.execute(
                "select spent_usd, reserved_usd from public.usage_days "
                "where user_id = %s and day = %s",
                (user_id, study_day(utcnow(), self._tz)),
            )
            row = await cur.fetchone() or {"spent_usd": 0, "reserved_usd": 0}
        used = Decimal(row["spent_usd"]) + Decimal(row["reserved_usd"])
        return {
            "used_usd": float(used),
            "target_usd": float(self.target),
            "cap_usd": float(self.cap),
            "available": used < self.cap,
        }
