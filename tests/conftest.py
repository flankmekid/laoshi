from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]


def _migrate(db_file: Path) -> str:
    url = f"sqlite:///{db_file.as_posix()}"
    cfg = AlembicConfig(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.attributes["url"] = url
    command.upgrade(cfg, "head")
    return url


@pytest.fixture
def fake_llm():
    from tests.fakes import FakeLLM

    return FakeLLM()


@pytest.fixture
def client(tmp_path, monkeypatch, fake_llm):
    monkeypatch.setenv("LAOSHI_DATA_DIR", str(tmp_path))
    _migrate(tmp_path / "laoshi.db")

    from app.main import create_app

    app = create_app()
    app.state.llm = fake_llm
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db(tmp_path) -> Session:
    """A migrated database session, without the web app."""
    from app.db import make_engine

    engine = make_engine(_migrate(tmp_path / "unit.db"))
    with Session(engine, expire_on_commit=False) as s:
        yield s
    engine.dispose()
