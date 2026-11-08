from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import settings_store, srs
from app.db import get_session
from app.models import Word
from app.templating import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_session)):
    settings = settings_store.get_all(db)
    return templates.TemplateResponse(request, "home.html", {
        "settings": settings,
        "word_count": db.scalar(select(func.count()).select_from(Word)) or 0,
        "counts": srs.counts(db, settings["daily_new_cards"]),
    })
