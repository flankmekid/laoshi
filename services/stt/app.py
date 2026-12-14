"""laoshi STT service: faster-whisper on CPU, plus an optional OpenAI-compatible cloud fallback."""

from __future__ import annotations

import asyncio
import logging
import os
import tempfile
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("laoshi.stt")

MODEL_NAME = os.getenv("STT_MODEL", "small")
DEVICE = os.getenv("STT_DEVICE", "cpu")
COMPUTE_TYPE = os.getenv("STT_COMPUTE_TYPE", "int8")
DEFAULT_LANGUAGE = os.getenv("STT_LANGUAGE", "zh")
MODEL_DIR = os.getenv("STT_MODEL_DIR", "/models")
MAX_BYTES = 25 * 1024 * 1024

CLOUD_BASE = os.getenv("STT_CLOUD_BASE_URL", "").rstrip("/")
CLOUD_KEY = os.getenv("STT_CLOUD_API_KEY", "")
CLOUD_MODEL = os.getenv("STT_CLOUD_MODEL", "whisper-large-v3-turbo")
CLOUD_PROVIDER = "cloud"

_state: dict[str, Any] = {
    "model": None,
    "status": "loading",
    "error": None,
    "load_seconds": None,
}
_ready = threading.Event()
_lock = threading.Lock()


def _load_model() -> None:
    started = time.perf_counter()
    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(
            MODEL_NAME,
            device=DEVICE,
            compute_type=COMPUTE_TYPE,
            download_root=MODEL_DIR,
        )
        _state.update(
            model=model,
            status="ready",
            error=None,
            load_seconds=time.perf_counter() - started,
        )
        log.info("faster-whisper %s ready in %.1fs", MODEL_NAME, _state["load_seconds"])
    except Exception as e:  # noqa: BLE001
        _state.update(status="error", error=str(e))
        log.exception("could not load faster-whisper")
    finally:
        _ready.set()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    threading.Thread(target=_load_model, daemon=True, name="stt-load").start()
    yield


app = FastAPI(title="laoshi STT", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


def _cloud_ready() -> bool:
    return bool(CLOUD_BASE and CLOUD_KEY)


def _suffix(filename: str | None, content_type: str | None) -> str:
    mapping = {
        "audio/webm": ".webm",
        "audio/ogg": ".ogg",
        "audio/mp4": ".m4a",
        "audio/mpeg": ".mp3",
        "audio/wav": ".wav",
        "audio/x-wav": ".wav",
        "audio/aac": ".aac",
    }
    if content_type:
        found = mapping.get(content_type.split(";")[0].strip().lower())
        if found:
            return found
    if filename and "." in filename:
        return "." + filename.rsplit(".", 1)[1].lower()[:8]
    return ".webm"


def _transcribe_local(path: str, language: str) -> dict[str, Any]:
    model = _state["model"]
    if model is None:
        raise RuntimeError("the local STT model is not loaded")
    with _lock:
        segments, info = model.transcribe(
            path,
            language=language or None,
            beam_size=5,
            vad_filter=True,
            condition_on_previous_text=False,
            word_timestamps=True,
        )
        pieces: list[str] = []
        words: list[dict[str, object]] = []
        for segment in segments:
            pieces.append(segment.text)
            for word in segment.words or []:
                words.append(
                    {
                        "word": word.word,
                        "start": float(word.start),
                        "end": float(word.end),
                        "probability": float(getattr(word, "probability", 0.0) or 0.0),
                    }
                )
        text = "".join(pieces).strip()
    return {
        "text": text,
        "words": words,
        "language": info.language,
        "language_probability": info.language_probability,
        "duration": info.duration,
        "model": MODEL_NAME,
    }


async def _transcribe_cloud(
    audio: bytes, filename: str | None, content_type: str | None, language: str
) -> dict[str, Any]:
    if not _cloud_ready():
        raise HTTPException(
            status_code=503,
            detail="cloud STT is not configured (set STT_CLOUD_BASE_URL and STT_CLOUD_API_KEY)",
        )
    url = f"{CLOUD_BASE}/audio/transcriptions"
    headers = {"Authorization": f"Bearer {CLOUD_KEY}"}
    files = {"file": (filename or "audio.webm", audio, content_type or "application/octet-stream")}
    data = {"model": CLOUD_MODEL, "response_format": "json"}
    if language:
        data["language"] = language
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers=headers, files=files, data=data)
    except httpx.HTTPError as e:
        raise HTTPException(status_code=503, detail=f"cloud STT is unreachable: {e}") from e
    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"cloud STT failed ({response.status_code}): {response.text[:200]}",
        )
    try:
        payload = response.json()
    except ValueError as e:
        raise HTTPException(status_code=502, detail="cloud STT returned invalid JSON") from e
    return {
        "text": str(payload.get("text") or "").strip(),
        "words": [],
        "language": payload.get("language", language),
        "duration": payload.get("duration"),
        "model": payload.get("model", CLOUD_MODEL),
        "provider": CLOUD_PROVIDER,
    }


@app.get("/health")
async def health():
    providers = {
        "local": _state["status"],
        "cloud": "ready" if _cloud_ready() else "unavailable",
    }
    if _state["status"] == "ready" or _cloud_ready():
        status = "ok"
    elif _state["status"] == "loading":
        status = "loading"
    else:
        status = "error"
    payload = {
        "status": status,
        "provider": "local" if _state["status"] == "ready" else CLOUD_PROVIDER,
        "providers": providers,
        "model": MODEL_NAME,
        "error": _state["error"],
    }
    code = 503 if status == "error" else 200
    return JSONResponse(status_code=code, content=payload)


@app.post("/transcribe")
async def transcribe(
    file: UploadFile = File(...),
    provider: str = Form("local"),
    language: str = Form(DEFAULT_LANGUAGE),
):
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="recording is too long")
    if len(data) < 200:
        raise HTTPException(status_code=422, detail="recording is empty")
    language = (language or DEFAULT_LANGUAGE).strip()

    if provider == CLOUD_PROVIDER:
        return await _transcribe_cloud(data, file.filename, file.content_type, language)
    if provider != "local":
        raise HTTPException(status_code=400, detail=f"unknown STT provider: {provider}")

    await asyncio.to_thread(_ready.wait, 300)
    if _state["status"] != "ready":
        raise HTTPException(
            status_code=503,
            detail=f"the local STT model is not ready: {_state['error'] or _state['status']}",
        )

    suffix = _suffix(file.filename, file.content_type)
    descriptor, path = tempfile.mkstemp(prefix="laoshi-stt-", suffix=suffix)
    os.close(descriptor)
    try:
        Path(path).write_bytes(data)
        return await asyncio.to_thread(_transcribe_local, path, language)
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001
        log.exception("transcription failed")
        raise HTTPException(status_code=500, detail=f"transcription failed: {e}") from e
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass
