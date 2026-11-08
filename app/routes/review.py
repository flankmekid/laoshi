import time

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import settings_store, srs
from app.db import get_session
from app.models import Card
from app.templating import templates

router = APIRouter()


def _version(card: Card) -> str:
    """Changes after every rating; stops a double tap from rating the same card twice."""
    return str(card.fsrs_state.get("last_review") or "new")


def _ctx(db: Session) -> dict:
    limit = settings_store.get(db, "daily_new_cards")
    card = srs.next_card(db, limit)
    return {
        "card": card,
        "counts": srs.counts(db, limit),
        "buttons": srs.preview(card) if card else [],
        "version": _version(card) if card else "",
        "shown_at": int(time.time() * 1000),
        "show_english": settings_store.get(db, "show_english"),
    }


@router.get("/review", response_class=HTMLResponse)
def review_page(request: Request, db: Session = Depends(get_session)):
    return templates.TemplateResponse(request, "review.html", _ctx(db))


@router.post("/review/{card_id}/rate", response_class=HTMLResponse)
def review_rate(request: Request, card_id: int, rating: int = Form(...),
                version: str = Form(""), shown_at: int = Form(0),
                db: Session = Depends(get_session)):
    card = db.get(Card, card_id)
    if card is not None and rating in (1, 2, 3, 4) and version == _version(card):
        elapsed = int(time.time() * 1000) - shown_at if shown_at else None
        srs.rate(db, card, rating, elapsed_ms=elapsed)
    name = "partials/review_card.html" if request.headers.get("HX-Request") else "review.html"
    return templates.TemplateResponse(request, name, _ctx(db))
