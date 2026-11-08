from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("LAOSHI_DATA_DIR", str(tmp_path))
    cfg = AlembicConfig(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    cfg.attributes["url"] = f"sqlite:///{(tmp_path / 'laoshi.db').as_posix()}"
    command.upgrade(cfg, "head")

    from app.main import create_app

    with TestClient(create_app()) as c:
        yield c
