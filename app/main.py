import asyncio
import contextlib
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import access as cf_access
from app import db, maintenance
from app.config import load_config
from app.llm import build_provider
from app.routes import chat, health, inbox, pages, review, settings, shadow, voice, words
from app.speech.service import build_voice_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("laoshi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    app.state.config = cfg
    app.state.backup_dir = maintenance.backup_dir_for(cfg.data_dir)
    engine = db.init_db(cfg.database_url)
    log.info("database: %s", cfg.db_path)
    # Tests may install their own provider / voice service before startup.
    if not hasattr(app.state, "llm"):
        app.state.llm = build_provider()
    log.info("llm provider: %s (default model %s)", app.state.llm.name,
             app.state.llm.default_model or "-")
    if not hasattr(app.state, "voice"):
        app.state.voice = build_voice_service(cfg.data_dir / "audio")
    app.state.voice.start_loading()

    jobs = None
    if os.environ.get("LAOSHI_MAINTENANCE", "on").lower() not in ("off", "0", "false"):
        jobs = asyncio.create_task(maintenance.run_forever(
            db._SessionLocal, cfg.db_path, cfg.data_dir / "audio", app.state.backup_dir))
    yield
    if jobs:
        jobs.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await jobs
    await app.state.llm.aclose()
    engine.dispose()


def create_app(access: cf_access.AccessConfig | None = None) -> FastAPI:
    """`access` overrides the Cloudflare Access settings from the environment (tests)."""
    app = FastAPI(title="laoshi", lifespan=lifespan, docs_url=None, redoc_url=None,
                  openapi_url=None)
    cf_access.install(app, access)
    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
    app.include_router(health.router)
    app.include_router(pages.router)
    app.include_router(settings.router)
    app.include_router(words.router)
    app.include_router(review.router)
    app.include_router(chat.router)
    app.include_router(voice.router)
    app.include_router(inbox.router)
    app.include_router(shadow.router)
    return app


app = create_app()
