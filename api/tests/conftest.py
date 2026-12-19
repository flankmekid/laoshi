"""Every test runs without live credentials and against a throwaway database."""

from __future__ import annotations

import asyncio
import os
import shutil
import sys
import tempfile
import time
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from uuid import uuid4

# These override the project .env, so a test can never reach a live service.
BLANK = (
    "DATABASE_URL", "DEEPSEEK_API_KEY", "QWEN_API_KEY", "SUPABASE_URL",
    "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_JWT_SECRET",
)
for _name in BLANK:
    os.environ[_name] = ""
os.environ["LAOSHI_TZ"] = "Europe/Bucharest"
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# ruff: noqa: E402
import httpx
import jwt
import psycopg
import pytest
from fastapi import FastAPI
from psycopg.rows import dict_row

from app.auth import build_verifier
from app.config import ROOT, Settings
from app.db import Database
from app.main import create_app
from app.migrate import apply_migrations
from app.services.chat import ChatEngine
from app.services.embeddings import HashEmbedder
from app.services.llm import LLMClient
from app.services.search import WebSearch
from app.services.speech import AudioStore, SpeechService
from app.services.usage import Meter
from tests import localdb
from tests.fakes import FakeModel


@pytest.fixture(scope="session")
def postgres() -> Iterator[str]:
    """URI of the throwaway server."""
    directory = Path(tempfile.mkdtemp(prefix="laoshi-pg-"))
    server, uri = localdb.start(directory)
    yield uri
    server.cleanup()
    shutil.rmtree(directory, ignore_errors=True)


@pytest.fixture(scope="session")
def database_url(postgres: str) -> str:
    uri = localdb.create_database(postgres, "laoshi_test")
    apply_migrations(uri, ROOT / "supabase" / "migrations")
    localdb.seed_hsk(uri, ROOT / "data" / "hsk")
    os.environ["DATABASE_URL"] = uri
    return uri


@pytest.fixture
async def conn(database_url: str) -> AsyncIterator[psycopg.AsyncConnection]:
    connection = await psycopg.AsyncConnection.connect(
        database_url, row_factory=dict_row, autocommit=True
    )
    await connection.execute("set search_path to public, extensions")
    yield connection
    await connection.close()


async def add_user(conn: psycopg.AsyncConnection) -> str:
    user_id = str(uuid4())
    await conn.execute(
        "insert into auth.users (id, aud, role, email) "
        "values (%s, 'authenticated', 'authenticated', %s)",
        (user_id, f"{user_id}@example.com"),
    )
    return user_id


@pytest.fixture
async def user_id(conn: psycopg.AsyncConnection) -> str:
    return await add_user(conn)


SECRET = "a-test-secret-that-is-long-enough-for-hs256"


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


@pytest.fixture
async def app(database_url: str, model: FakeModel, tmp_path: Path) -> AsyncIterator[FastAPI]:
    """The real application with a fake model, and without the background worker."""
    application = create_app()
    settings = Settings(
        database_url=database_url,
        supabase_jwt_secret=SECRET,
        var_dir=tmp_path,
        tts_service_url="http://tts",
        stt_service_url="http://stt",
    )
    state = application.state
    state.settings = settings
    state.verifier = build_verifier(settings)
    state.embedder = HashEmbedder()
    state.db = Database(database_url)
    await state.db.open()
    state.meter = Meter(state.db.meter_pool, tz=settings.laoshi_tz)
    state.llm = LLMClient(
        base_url="http://model",
        api_key="test",
        default_model="deepseek-flash",
        transport=model.transport(),
        meter=state.meter,
    )
    state.vision = None
    state.search = WebSearch(
        base_url="http://model", api_key="test", meter=state.meter, transport=model.transport()
    )
    state.chat = ChatEngine(state)
    state.speech = SpeechService(
        stt_url=settings.stt_service_url,
        tts_url=settings.tts_service_url,
        store=AudioStore(tmp_path / "audio"),
        http=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(
                    200, content=b"RIFFfake", headers={"content-type": "audio/wav"}
                )
            )
        ),
    )
    yield application
    await state.chat.drain()
    await state.llm.aclose()
    await state.search.aclose()
    await state.speech.aclose()
    await state.db.close()


def client_for(app: FastAPI, user_id: str) -> httpx.AsyncClient:
    token = jwt.encode(
        {"sub": user_id, "aud": "authenticated", "role": "authenticated", "exp": time.time() + 600},
        SECRET,
        algorithm="HS256",
    )
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://api",
        headers={"Authorization": f"Bearer {token}"},
    )


@pytest.fixture
async def client(app: FastAPI, user_id: str) -> AsyncIterator[httpx.AsyncClient]:
    async with client_for(app, user_id) as http:
        yield http
