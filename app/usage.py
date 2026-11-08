"""LLM spend summaries from llm_usage."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import LlmUsage
from app.timeutil import utcnow


@dataclass
class MonthUsage:
    month: str  # "2026-11"
    calls: int
    input_tokens: int
    cached_tokens: int
    output_tokens: int
    cost_usd: float

    @property
    def cache_hit_pct(self) -> int:
        return round(100 * self.cached_tokens / self.input_tokens) if self.input_tokens else 0


def by_month(db: Session, months: int = 6, now: datetime | None = None) -> list[MonthUsage]:
    """Newest first; the current month is always included, even with no calls."""
    now = now or utcnow()
    month = func.strftime("%Y-%m", LlmUsage.created_at)
    rows = db.execute(
        select(month, func.count(), func.sum(LlmUsage.input_tokens), func.sum(LlmUsage.cached_tokens),
               func.sum(LlmUsage.output_tokens), func.sum(LlmUsage.cost_usd))
        .group_by(month).order_by(month.desc()).limit(months)
    ).all()
    out = [MonthUsage(m, c, i or 0, ca or 0, o or 0, cost or 0.0) for m, c, i, ca, o, cost in rows]
    current = f"{now:%Y-%m}"
    if not out or out[0].month != current:
        out.insert(0, MonthUsage(current, 0, 0, 0, 0, 0.0))
    return out[:months]


def by_purpose_this_month(db: Session, now: datetime | None = None) -> list[tuple[str, int, float]]:
    now = now or utcnow()
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return [(p, c, cost or 0.0) for p, c, cost in db.execute(
        select(LlmUsage.purpose, func.count(), func.sum(LlmUsage.cost_usd))
        .where(LlmUsage.created_at >= start).group_by(LlmUsage.purpose)
        .order_by(func.sum(LlmUsage.cost_usd).desc())
    )]
