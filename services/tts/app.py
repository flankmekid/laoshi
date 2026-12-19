"""laoshi TTS service: one endpoint for every provider."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("laoshi.tts")

MAX_TEXT = 4000


class SynthesizeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    voice_id: str | None = None
    provider: str | None = None


def build_providers() -> dict:
    providers: dict = {}
    if os.getenv("TTS_EDGE_ONLY") != "1":
        try:
            import kokoro  # noqa: F401

            from providers import KokoroProvider

            providers["local"] = KokoroProvider()
        except Exception:  # noqa: BLE001
            log.warning("local Kokoro provider is unavailable", exc_info=True)
    try:
        import edge_tts  # noqa: F401

        from providers import EdgeProvider

        providers["edge"] = EdgeProvider()
    except Exception:  # noqa: BLE001
        log.warning("cloud edge provider is unavailable", exc_info=True)
    return providers


async def _preload(name: str, provider, status: dict) -> None:
    status[name] = "loading"
    try:
        await provider.load()
        status[name] = "ready"
        log.info("%s TTS provider is ready", name)
    except Exception as e:  # noqa: BLE001
        status[name] = "error"
        log.exception("%s TTS provider failed to load: %s", name, e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    providers = build_providers()
    statuses = {name: ("ready" if name == "edge" else "loading") for name in providers}
    app.state.providers = providers
    app.state.statuses = statuses
    preload = os.getenv("TTS_PRELOAD", "1").lower() not in ("0", "false", "off")
    tasks = []
    if preload and "local" in providers:
        tasks.append(asyncio.create_task(_preload("local", providers["local"], statuses)))
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(title="laoshi TTS", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


@app.get("/health")
async def health():
    providers = getattr(app.state, "providers", {})
    statuses = getattr(app.state, "statuses", {})
    usable = [name for name, status in statuses.items() if status == "ready"]
    if usable:
        overall = "ok"
    elif any(status == "loading" for status in statuses.values()):
        overall = "loading"
    else:
        overall = "error"
    return {
        "status": overall,
        "providers": statuses,
        "default": next(iter(usable), None),
    }


@app.get("/voices")
async def voices(provider: str | None = None):
    providers = getattr(app.state, "providers", {})
    items = []
    for name, item in providers.items():
        if provider and name != provider:
            continue
        items.extend(voice.to_dict() for voice in item.voices)
    return {"voices": items, "providers": list(providers.keys())}


@app.post("/synthesize")
async def synthesize(payload: SynthesizeRequest):
    providers = getattr(app.state, "providers", {})
    if not providers:
        raise HTTPException(status_code=503, detail="no TTS provider is available")
    name = payload.provider or "local"
    provider = providers.get(name)
    if name == "local" and (provider is None or app.state.statuses.get(name) == "error"):
        raise HTTPException(status_code=503, detail="Local speech unavailable. Choose Cloud in Customize.")
    if provider is None:
        raise HTTPException(status_code=400, detail=f"unknown TTS provider: {name}")
    try:
        wav = await provider.synthesize(payload.text, payload.voice_id)
    except Exception as e:  # noqa: BLE001
        log.exception("%s TTS failed", name)
        detail = ("Local speech unavailable. Choose Cloud in Customize." if name == "local"
                  else "Cloud speech unavailable. Try again in a moment.")
        raise HTTPException(status_code=503, detail=detail) from e
    return Response(
        content=wav,
        media_type="audio/wav",
        headers={"X-TTS-Provider": name, "Cache-Control": "no-store"},
    )
