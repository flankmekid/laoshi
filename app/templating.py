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
