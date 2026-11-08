from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import settings_store
from app.db import get_session
from app.templating import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_session)):
    return templates.TemplateResponse(
        request, "home.html", {"settings": settings_store.get_all(db)}
    )
