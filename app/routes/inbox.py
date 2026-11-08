from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import WordInbox
from app.templating import templates
from app.vocab import inbox

router = APIRouter()


@router.get("/inbox", response_class=HTMLResponse)
def inbox_page(request: Request, db: Session = Depends(get_session)):
    return templates.TemplateResponse(request, "inbox.html", {"items": inbox.pending(db)})


def _item(db: Session, item_id: int) -> WordInbox:
    item = db.get(WordInbox, item_id)
    if item is None:
        raise HTTPException(404)
    return item


def _done(request: Request, item: WordInbox, accepted: bool):
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(request, "partials/inbox_done.html",
                                          {"item": item, "accepted": accepted})
    return RedirectResponse("/inbox", status_code=303)


@router.post("/inbox/{item_id}/accept")
def inbox_accept(request: Request, item_id: int, pinyin: str = Form(None), english: str = Form(None),
                 db: Session = Depends(get_session)):
    item = _item(db, item_id)
    inbox.accept(db, item, pinyin, english)
    return _done(request, item, True)


@router.post("/inbox/{item_id}/reject")
def inbox_reject(request: Request, item_id: int, db: Session = Depends(get_session)):
    item = _item(db, item_id)
    inbox.reject(db, item)
    return _done(request, item, False)


@router.post("/inbox/accept-all")
def inbox_accept_all(db: Session = Depends(get_session)):
    for item in inbox.pending(db):
        inbox.accept(db, item)
    return RedirectResponse("/inbox", status_code=303)
