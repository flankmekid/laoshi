import logging
import time

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from app import settings_store
from app.db import get_session
from app.deps import get_llm, get_voice
from app.llm.base import LLMProvider
from app.models import ChatSession, Turn
from app.routes.voice import transcribe_upload
from app.speech.base import SpeechError
from app.speech.service import VoiceService
from app.templating import templates
from app.tutor import shadow
from app.vocab import pinyin as py

router = APIRouter()
log = logging.getLogger("laoshi.shadow")


@router.get("/shadow", response_class=HTMLResponse)
def shadow_page(request: Request, db: Session = Depends(get_session)):
    s = shadow.current_session(db)
    return templates.TemplateResponse(request, "shadow.html", {
        "target": shadow.latest_target(db, s),
        "show_english": settings_store.get(db, "show_english"),
        "from_llm": True,
    })


@router.post("/shadow/next", response_class=HTMLResponse)
async def shadow_next(request: Request, db: Session = Depends(get_session),
                      llm: LLMProvider = Depends(get_llm), voice: VoiceService = Depends(get_voice)):
    s = shadow.current_session(db)
    target, from_llm = await shadow.new_sentence(db, llm, s)
    voice.start_tts(f"turn-{target.id}", target.hanzi, settings_store.get(db, "tts_voice"))
    return templates.TemplateResponse(request, "partials/shadow_card.html", {
        "target": target, "from_llm": from_llm,
        "show_english": settings_store.get(db, "show_english"),
    })


@router.post("/api/shadow/{turn_id}")
async def shadow_attempt(turn_id: int, audio: UploadFile = File(...),
                         db: Session = Depends(get_session), voice: VoiceService = Depends(get_voice)):
    target = db.get(Turn, turn_id)
    if target is None or target.role != "tutor":
        raise HTTPException(404)
    session = db.get(ChatSession, target.session_id)
    if session is None or session.mode != "shadowing":
        raise HTTPException(404)
    timings: dict[str, float] = {}
    t0 = time.perf_counter()
    try:
        clip, said = await transcribe_upload(voice, audio, timings)
    except SpeechError as e:
        return JSONResponse({"error": str(e)}, status_code=503)
    if not said:
        return JSONResponse({"error": "I didn't catch that. Hold the button and try again."},
                            status_code=422)
    db.add(Turn(session_id=session.id, role="user", hanzi=said, pinyin=py.from_hanzi(said),
                audio_path=clip))
    db.commit()
    result = shadow.compare(target.hanzi, said)
    log.info("timing shadow attempt convert=%.0fms stt=%.0fms total=%.0fms score=%d",
             timings.get("convert", 0), timings.get("stt", 0), (time.perf_counter() - t0) * 1000,
             result["score"])
    html = templates.get_template("partials/shadow_result.html").render(r=result)
    return {"said": said, "score": result["score"], "perfect": result["perfect"], "html": html}
