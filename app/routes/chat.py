from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import settings_store
from app.db import get_session
from app.deps import get_llm
from app.llm.base import LLMProvider
from app.models import ChatSession
from app.templating import templates
from app.timeutil import utcnow
from app.tutor import service
from app.tutor.scenarios import SCENARIOS

router = APIRouter()


def load_session(db: Session, session_id: int) -> ChatSession:
    s = db.scalars(select(ChatSession).options(selectinload(ChatSession.turns))
                   .where(ChatSession.id == session_id)).first()
    if s is None or s.mode == "shadowing":
        raise HTTPException(404, "No such conversation")
    return s


@router.get("/chat", response_class=HTMLResponse)
def chat_index(request: Request, db: Session = Depends(get_session)):
    recent = db.scalars(
        select(ChatSession).options(selectinload(ChatSession.turns))
        .where(ChatSession.mode != "shadowing")
        .order_by(ChatSession.id.desc()).limit(15)
    ).all()
    return templates.TemplateResponse(request, "chat_index.html",
                                      {"recent": recent, "scenarios": SCENARIOS})


@router.post("/chat")
async def chat_start(mode: str = Form("free"), scenario: str = Form(""),
                     db: Session = Depends(get_session), llm: LLMProvider = Depends(get_llm)):
    if mode != "scenario" or scenario not in SCENARIOS:
        mode, scenario = "free", ""
    s = ChatSession(mode=mode, scenario=scenario or None)
    db.add(s)
    db.commit()
    url = f"/chat/{s.id}"
    try:
        await service.opening_turn(db, llm, s)
    except service.TutorError:
        url += "?start_failed=1"
    return RedirectResponse(url, status_code=303)


@router.get("/chat/{session_id}", response_class=HTMLResponse)
def chat_page(request: Request, session_id: int, start_failed: int = 0,
              db: Session = Depends(get_session)):
    s = load_session(db, session_id)
    return templates.TemplateResponse(request, "chat_session.html", {
        "s": s, "scenario": SCENARIOS.get(s.scenario or ""),
        "show_english": settings_store.get(db, "show_english"),
        "start_failed": bool(start_failed),
        "voice": request.app.state.voice.enabled,
    })


@router.post("/chat/{session_id}/turn", response_class=HTMLResponse)
async def chat_turn(request: Request, session_id: int, text: str = Form(""),
                    db: Session = Depends(get_session), llm: LLMProvider = Depends(get_llm)):
    s = load_session(db, session_id)
    show_english = settings_store.get(db, "show_english")
    try:
        user, tutor = await service.tutor_turn(db, llm, s, text)
    except service.TutorError as e:
        return templates.TemplateResponse(
            request, "partials/chat_error.html", {"error": str(e), "text": text}, status_code=200)
    if not request.headers.get("HX-Request"):
        return RedirectResponse(f"/chat/{s.id}", status_code=303)
    return templates.TemplateResponse(request, "partials/turn_pair.html",
                                      {"turns": [user, tutor], "show_english": show_english})


@router.post("/chat/{session_id}/end")
def chat_end(session_id: int, db: Session = Depends(get_session)):
    s = load_session(db, session_id)
    s.ended_at = s.ended_at or utcnow()
    db.commit()
    return RedirectResponse("/chat", status_code=303)
