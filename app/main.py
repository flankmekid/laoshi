import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import load_config
from app.db import init_db
from app.llm import build_provider
from app.routes import chat, health, inbox, pages, review, settings, shadow, voice, words
from app.speech.service import build_voice_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("laoshi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    app.state.config = cfg
    engine = init_db(cfg.database_url)
    log.info("database: %s", cfg.db_path)
    # Tests may install their own provider before startup.
    if not hasattr(app.state, "llm"):
        app.state.llm = build_provider()
    log.info("llm provider: %s (default model %s)", app.state.llm.name,
             app.state.llm.default_model or "-")
    if not hasattr(app.state, "voice"):
        app.state.voice = build_voice_service(cfg.data_dir / "audio")
    app.state.voice.start_loading()
    yield
    await app.state.llm.aclose()
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="laoshi", lifespan=lifespan, docs_url=None, redoc_url=None)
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
