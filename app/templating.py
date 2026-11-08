from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.timeutil import humanize_interval, utcnow

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


def due_label(card) -> str:
    if card is None:
        return ""
    if card.last_review_at is None:
        return "new"
    delta = card.due_at - utcnow()
    if delta.total_seconds() <= 0:
        return "due"
    return "in " + humanize_interval(delta)


templates.env.filters["due_label"] = due_label


def inbox_count() -> int:
    from app import db
    from app.vocab import inbox

    if db._SessionLocal is None:
        return 0
    with db._SessionLocal() as s:
        return inbox.pending_count(s)


templates.env.globals["inbox_count"] = inbox_count
