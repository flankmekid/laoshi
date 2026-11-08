"""SQLAlchemy engine and session. SQLite in WAL mode."""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _record):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()

    return engine


_SessionLocal: sessionmaker[Session] | None = None


def init_db(url: str) -> Engine:
    global _SessionLocal
    engine = make_engine(url)
    _SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
    return engine


def get_session() -> Iterator[Session]:
    """FastAPI dependency."""
    assert _SessionLocal is not None, "init_db() was not called"
    with _SessionLocal() as session:
        yield session
