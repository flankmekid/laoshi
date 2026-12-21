import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.auth import build_verifier
from app.config import Settings, get_settings
from app.db import Database
from app.migrate import apply_migrations
from app.routes import (
    account,
    characters,
    chats,
    idle,
    library,
    me,
    onboarding,
    pdf,
    placement,
    reader,
    review,
    sessions,
    starters,
    tests,
    voice,
    words,
    world,
)
from app.seed_words import seed
from app.services.embeddings import build_embedder
from app.services.chat import ChatEngine
from app.services.llm import LLMClient, LLMError
from app.services.search import WebSearch
from app.services.speech import AudioStore, SpeechError, SpeechService
from app.services.usage import BudgetExceeded, Meter, PriceUnknown, load_prices
from app.services.worker import worker

log = logging.getLogger("laoshi")


def build_llm(settings: Settings, meter: Meter) -> LLMClient | None:
    if not settings.deepseek_api_key:
        return None
    return LLMClient(
        name="deepseek",
        base_url=settings.deepseek_base_url,
        api_key=settings.deepseek_api_key,
        default_model=settings.deepseek_model,
        # Non-thinking mode: thinking is the API default and adds seconds of latency.
        extra_body={"thinking": {"type": "disabled"}},
        timeout=120,
        meter=meter,
    )


def build_vision(settings: Settings, meter: Meter) -> LLMClient | None:
    if not settings.qwen_api_key:
        return None
    return LLMClient(
        name="qwen-vision",
        base_url=settings.qwen_base_url,
        api_key=settings.qwen_api_key,
        default_model=settings.qwen_vision_model,
        timeout=180,
        meter=meter,
    )


def build_search(settings: Settings, meter: Meter) -> WebSearch | None:
    if not (settings.search_enabled and settings.deepseek_api_key):
        return None
    return WebSearch(
        base_url=settings.deepseek_base_url, api_key=settings.deepseek_api_key, meter=meter
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
    )
    if settings.auto_migrate:
        await run_in_threadpool(
            apply_migrations, settings.database_url, settings.migrations_dir
        )
    if settings.seed_on_start:
        await run_in_threadpool(seed, settings.database_url, settings.data_dir)

    app.state.settings = settings
    app.state.verifier = build_verifier(settings)
    app.state.embedder = build_embedder(settings)
    if getattr(app.state.embedder, "name", "").startswith("sentence-transformers"):
        try:
            # Download and load before the first chat, so a cold memory lookup does not
            # stall the first message. Failure is non-fatal: memory retrieval retries lazily.
            await app.state.embedder.embed(["warm-up"])
            log.info("embedding model ready: %s", app.state.embedder.name)
        except Exception:
            log.exception("embedding model warm-up failed; memory retrieval will retry")
    app.state.db = Database(settings.database_url)
    await app.state.db.open()
    app.state.meter = Meter(
        app.state.db.meter_pool,
        tz=settings.laoshi_tz,
        cap_usd=settings.daily_cap_usd,
        target_usd=settings.daily_target_usd,
        prices=load_prices(settings.model_prices_json),
    )
    app.state.llm = build_llm(settings, app.state.meter)
    app.state.vision = build_vision(settings, app.state.meter)
    app.state.search = build_search(settings, app.state.meter)
    app.state.chat = ChatEngine(app.state)
    settings.var_dir.mkdir(parents=True, exist_ok=True)
    app.state.speech = SpeechService(
        stt_url=settings.stt_service_url,
        tts_url=settings.tts_service_url,
        store=AudioStore(settings.var_dir / "audio"),
        enabled=settings.voice_enabled,
    )
    background = asyncio.create_task(worker(app.state))

    try:
        yield
    finally:
        background.cancel()
        with suppress(asyncio.CancelledError):
            await background
        await app.state.chat.drain()
        for client in (app.state.llm, app.state.vision, app.state.search):
            if client is not None:
                await client.aclose()
        await app.state.speech.aclose()
        await app.state.db.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="laoshi API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    @app.exception_handler(LLMError)
    async def llm_error_handler(_request: Request, exc: LLMError):
        log.warning("LLM error: %s", exc)
        return JSONResponse(status_code=502, content={"detail": "the language model failed"})

    @app.exception_handler(BudgetExceeded)
    async def budget_handler(_request: Request, exc: BudgetExceeded):
        return JSONResponse(status_code=429, content={"detail": str(exc), "code": "daily_budget"})

    @app.exception_handler(PriceUnknown)
    async def price_handler(_request: Request, exc: PriceUnknown):
        log.error("%s", exc)
        return JSONResponse(
            status_code=503, content={"detail": str(exc), "code": "unpriced_model"}
        )

    @app.exception_handler(SpeechError)
    async def speech_error_handler(_request: Request, exc: SpeechError):
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.get("/health")
    @app.get("/api/health")
    async def health(request: Request):
        db_ok = False
        try:
            async with request.app.state.db.pool.connection() as conn:
                await conn.execute("select 1")
            db_ok = True
        except Exception:  # noqa: BLE001
            log.exception("health: database check failed")
        speech = getattr(request.app.state, "speech", None)
        voice_health = await speech.health() if speech is not None else {"stt": "off", "tts": "off"}
        embedder = getattr(request.app.state, "embedder", None)
        payload = {
            "status": "ok" if db_ok else "degraded",
            "db": "ok" if db_ok else "error",
            "voice": voice_health,
            "embeddings": getattr(embedder, "name", "unknown"),
            "llm": getattr(request.app.state, "llm", None) is not None,
            "vision": getattr(request.app.state, "vision", None) is not None,
        }
        return JSONResponse(status_code=200 if db_ok else 503, content=payload)

    for router in (
        me.router,
        characters.router,
        words.router,
        world.router,
        library.router,
        account.router,
        review.router,
        chats.router,
        sessions.router,
        starters.router,
        tests.router,
        idle.router,
        placement.router,
        onboarding.router,
        reader.router,
        pdf.router,
        voice.router,
    ):
        app.include_router(router)

    return app


app = create_app()
