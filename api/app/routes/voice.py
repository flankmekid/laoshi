import logging
import math
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from psycopg import AsyncConnection
from starlette.concurrency import run_in_threadpool

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user
from app.schemas import TtsIn
from app.services.speech import SpeechError, audio_url
from app.services.store import ensure_user, get_active_character, settings_from_profile
from app.services.tone import ToneError, analyze_tone, recording_seconds
from app.services.usage import PriceUnknown, Reservation, purpose

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.voice")

MAX_AUDIO_BYTES = 25 * 1024 * 1024


def _speech(request: Request):
    speech = getattr(request.app.state, "speech", None)
    if speech is None or not speech.enabled:
        raise HTTPException(status_code=503, detail="voice is switched off")
    return speech


async def _reserve_stt(request: Request, provider: str, audio: bytes) -> Reservation | None:
    """Charge cloud transcription by the measured length, in whole minutes."""
    if provider == "local":
        return None
    price = request.app.state.settings.stt_cloud_usd_per_minute
    if price is None:
        raise PriceUnknown("cloud transcription has no price; set STT_CLOUD_USD_PER_MINUTE")
    try:
        minutes = math.ceil(await run_in_threadpool(recording_seconds, audio) / 60)
    except ToneError as e:
        raise HTTPException(status_code=422, detail="this recording cannot be read") from e
    with purpose("speech"):
        return await request.app.state.meter.reserve(
            provider=provider, model="transcription", amount=Decimal(str(price)) * minutes
        )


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
    reservation = await _reserve_stt(request, chosen, data)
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
    finally:
        # The provider reports no duration, so the reserved minutes are the recorded cost.
        if reservation is not None:
            await request.app.state.meter.settle(reservation, reservation.amount)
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
    cur = await conn.execute(
        "select 1 from public.words where hanzi = %s or example_zh = %s limit 1",
        (body.text, body.text),
    )
    owner = None if await cur.fetchone() else user.id
    try:
        name = await speech.tts(text=body.text, voice_id=voice, provider=provider, owner=owner)
    except SpeechError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
    return {"audio_url": audio_url(name), "provider": provider}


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
    if path is None or not path.exists() or not speech.store.readable_by(name, user.id):
        raise HTTPException(status_code=404, detail="audio not found")
    media_type = "audio/wav" if path.suffix == ".wav" else "application/octet-stream"
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )
