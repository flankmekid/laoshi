"""Voice endpoints: one push-to-talk turn, and synthesized audio."""

import logging
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app import settings_store
from app.db import get_session
from app.deps import get_llm, get_voice
from app.llm.base import LLMProvider
from app.models import Turn, Word
from app.routes.chat import load_session
from app.speech import audio as audio_util
from app.speech.base import SpeechError
from app.speech.service import VoiceService
from app.templating import templates
from app.tutor import service as tutor

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.voice")

_EXT = {"audio/webm": ".webm", "audio/ogg": ".ogg", "audio/mp4": ".m4a", "audio/mpeg": ".mp3",
        "audio/wav": ".wav", "audio/x-wav": ".wav", "audio/aac": ".aac"}


async def save_upload(voice: VoiceService, upload: UploadFile) -> tuple[str, Path]:
    data = await upload.read(audio_util.MAX_UPLOAD_BYTES + 1)
    if len(data) > audio_util.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Recording is too long")
    if len(data) < 200:
        raise HTTPException(422, "Recording is empty")
    ext = _EXT.get((upload.content_type or "").split(";")[0].strip(), ".webm")
    rel = f"rec/{time.strftime('%Y%m%d')}-{uuid.uuid4().hex[:12]}{ext}"
    path = voice.audio_dir / rel
    path.write_bytes(data)
    return rel, path


async def transcribe_upload(voice: VoiceService, upload: UploadFile,
                            timings: dict[str, float]) -> tuple[str, str]:
    """Save, convert and transcribe a recording. Returns (stored clip path, transcript)."""
    t = time.perf_counter()
    rel, src = await save_upload(voice, upload)
    wav = src.with_suffix(".16k.wav")
    try:
        await audio_util.to_wav_16k_mono(src, wav)
        timings["convert"] = (time.perf_counter() - t) * 1000
        t = time.perf_counter()
        text = await voice.transcribe(wav)
        timings["stt"] = (time.perf_counter() - t) * 1000
    finally:
        wav.unlink(missing_ok=True)
    return rel, text


def _ms(timings: dict[str, float]) -> str:
    return " ".join(f"{k}={v:.0f}ms" for k, v in timings.items())


@router.post("/turn")
async def voice_turn(session_id: int = Form(...), audio: UploadFile = File(...),
                     db: Session = Depends(get_session), llm: LLMProvider = Depends(get_llm),
                     voice: VoiceService = Depends(get_voice)):
    t0 = time.perf_counter()
    timings: dict[str, float] = {}
    s = load_session(db, session_id)
    if s.ended_at:
        return JSONResponse({"error": "This conversation has ended."}, status_code=409)
    try:
        clip, transcript = await transcribe_upload(voice, audio, timings)
    except SpeechError as e:
        return JSONResponse({"error": str(e)}, status_code=503)
    if not transcript:
        return JSONResponse({"error": "I didn't catch that. Hold the button and try again."},
                            status_code=422)
    try:
        user, reply = await tutor.tutor_turn(db, llm, s, transcript, timings)
    except tutor.TutorError as e:
        log.info("timing voice turn FAILED %s", _ms(timings))
        return JSONResponse({"error": f"Tutor error: {e}", "transcript": transcript}, status_code=502)

    user.audio_path = clip
    reply.audio_path = f"tts/turn-{reply.id}.wav"
    db.commit()
    voice.start_tts(f"turn-{reply.id}", reply.hanzi, settings_store.get(db, "tts_voice"))

    timings["total_to_text"] = (time.perf_counter() - t0) * 1000
    log.info("timing voice turn session=%d %s", s.id, _ms(timings))
    html = templates.get_template("partials/turn_pair.html").render(
        turns=[user, reply], show_english=settings_store.get(db, "show_english"))
    return {
        "transcript": user.hanzi,
        "transcript_pinyin": user.pinyin,
        "reply": {"hanzi": reply.hanzi, "pinyin": reply.pinyin, "english": reply.english},
        "corrections": reply.corrections,
        "new_words": reply.new_words,
        "audio_url": f"/api/tts/{reply.id}",
        "html": html,
        "timings_ms": {k: round(v) for k, v in timings.items()},
    }


def _audio_response(path) -> FileResponse:
    return FileResponse(path, media_type="audio/wav",
                        headers={"Cache-Control": "private, max-age=604800"})


@router.get("/tts/{turn_id}")
async def tts_turn(turn_id: int, db: Session = Depends(get_session),
                   voice: VoiceService = Depends(get_voice)):
    turn = db.get(Turn, turn_id)
    if turn is None or turn.role != "tutor":
        raise HTTPException(404)
    try:
        path = await voice.get_tts(f"turn-{turn.id}", turn.hanzi, settings_store.get(db, "tts_voice"))
    except SpeechError as e:
        raise HTTPException(503, str(e)) from e
    return _audio_response(path)


@router.get("/tts/word/{word_id}")
async def tts_word(word_id: int, db: Session = Depends(get_session),
                   voice: VoiceService = Depends(get_voice)):
    word = db.get(Word, word_id)
    if word is None:
        raise HTTPException(404)
    try:
        path = await voice.get_tts(f"word-{word.id}", word.hanzi, settings_store.get(db, "tts_voice"))
    except SpeechError as e:
        raise HTTPException(503, str(e)) from e
    return _audio_response(path)
