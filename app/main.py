import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import load_config
from app.db import init_db
from app.routes import health, pages, review, settings, words

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    engine = init_db(cfg.database_url)
    logging.getLogger("laoshi").info("database: %s", cfg.db_path)
    yield
    engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title="laoshi", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
    app.include_router(health.router)
    app.include_router(pages.router)
    app.include_router(settings.router)
    app.include_router(words.router)
    app.include_router(review.router)
    return app


app = create_app()
