import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from psycopg import AsyncConnection
from starlette.concurrency import run_in_threadpool

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import TtsIn
from app.services.speech import SpeechError
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.services.tone import ToneError, analyze_tone

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.voice")

MAX_AUDIO_BYTES = 25 * 1024 * 1024


def _speech(request: Request):
    speech = getattr(request.app.state, "speech", None)
    if speech is None or not speech.enabled:
        raise HTTPException(status_code=503, detail="voice is switched off")
    return speech


@router.post("/voice/stt")
async def transcribe(
    request: Request,
    audio: UploadFile = File(...),
    provider: str | None = Form(default=None),
    tone: bool = Form(default=False),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    speech = _speech(request)
    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="recording is too long")
    if len(data) < 200:
        raise HTTPException(status_code=422, detail="recording is empty")
    chosen = provider or settings.get("stt_provider") or "local"
    try:
        result = await speech.stt(
            audio=data,
            filename=audio.filename or "audio.webm",
            content_type=(audio.content_type or "application/octet-stream"),
            provider=chosen,
            language="zh",
        )
    except SpeechError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    tones = None
    if tone and result.get("words"):
        try:
            tones = await run_in_threadpool(analyze_tone, data, result["words"])
        except ToneError as e:
            log.warning("tone analysis skipped: %s", e)
        except Exception:  # noqa: BLE001
            log.exception("tone analysis failed")
    return {"text": result["text"], "provider": chosen, "tones": tones}


@router.post("/voice/tts")
async def synthesize(
    body: TtsIn,
    request: Request,
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    profile = await ensure_user(conn, user.id, user.email)
    settings = settings_from_profile(profile)
    character = await get_active_character(conn, user.id)
    speech = _speech(request)
    provider = body.provider or settings.get("tts_provider") or "local"
    voice = body.voice_id if body.voice_id is not None else character.get("voice_id")
    try:
        name = await speech.tts(text=body.text, voice_id=voice, provider=provider)
    except SpeechError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return {"audio_url": f"/api/audio/{name}", "provider": provider}


@router.get("/voice/voices")
async def voices(
    request: Request,
    provider: str | None = None,
    user: AuthUser = Depends(current_user),
) -> dict:
    speech = _speech(request)
    return await speech.voice_catalog(provider)


@router.get("/voice/status")
async def voice_status(
    request: Request,
    user: AuthUser = Depends(current_user),
) -> dict:
    speech = getattr(request.app.state, "speech", None)
    if speech is None or not speech.enabled:
        return {
            "enabled": False,
            "stt": {"status": "off", "providers": []},
            "tts": {"status": "off", "providers": []},
        }
    return await speech.service_status()


@router.get("/audio/{name}")
async def audio_file(
    name: str,
    request: Request,
    user: AuthUser = Depends(current_user),
):
    speech = getattr(request.app.state, "speech", None)
    if speech is None:
        raise HTTPException(status_code=404, detail="audio not found")
    path = speech.store.path(name)
    if path is None or not path.exists():
        raise HTTPException(status_code=404, detail="audio not found")
    media_type = "audio/wav" if path.suffix == ".wav" else "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )
