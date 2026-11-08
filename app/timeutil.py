"""Time helpers. DB stores naive UTC; py-fsrs wants aware UTC."""

from datetime import UTC, datetime, timedelta

# The study day rolls over at 04:00 local time (late-night reviews count for "today").
DAY_ROLLOVER_HOUR = 4


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def to_aware(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def to_naive(dt: datetime) -> datetime:
    return dt.astimezone(UTC).replace(tzinfo=None) if dt.tzinfo else dt


def study_day_start(now_utc: datetime) -> datetime:
    """Start of the current study day, as naive UTC. Uses the server's local timezone (TZ)."""
    local = to_aware(now_utc).astimezone()
    start = local.replace(hour=DAY_ROLLOVER_HOUR, minute=0, second=0, microsecond=0)
    if local < start:
        start -= timedelta(days=1)
    return to_naive(start)


def humanize_interval(delta: timedelta) -> str:
    s = max(0, int(delta.total_seconds()))
    if s < 3600:
        return f"{max(1, round(s / 60))}m"
    if s < 86400:
        return f"{round(s / 3600)}h"
    days = s / 86400
    if days < 30:
        return f"{round(days)}d"
    if days < 365:
        return f"{days / 30:.1f}mo".replace(".0mo", "mo")
    return f"{days / 365:.1f}y".replace(".0y", "y")
