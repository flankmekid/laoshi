from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def to_utc(value: datetime) -> datetime:
    """Postgres timestamptz values arrive aware; be strict about naive input."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def study_day_start(now: datetime, tz_name: str) -> datetime:
    """Local midnight in the configured timezone, as UTC."""
    local = now.astimezone(ZoneInfo(tz_name))
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc)


def study_day_end(now: datetime, tz_name: str) -> datetime:
    """Next local midnight in the configured timezone, as UTC."""
    zone = ZoneInfo(tz_name)
    local = now.astimezone(zone)
    next_day = local.date() + timedelta(days=1)
    end = datetime(next_day.year, next_day.month, next_day.day, tzinfo=zone)
    return end.astimezone(timezone.utc)


def study_day(now: datetime, tz_name: str) -> date:
    return now.astimezone(ZoneInfo(tz_name)).date()
