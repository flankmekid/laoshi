from alembic import context

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.config import load_config
from app.db import Base, make_engine

config = context.config
target_metadata = Base.metadata


def _url() -> str:
    # Tests can pass a URL through the Alembic Config.
    return config.attributes.get("url") or load_config().database_url


def run_migrations_offline() -> None:
    context.configure(url=_url(), target_metadata=target_metadata,
                      literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(_url())
    with engine.connect() as connection:
        # render_as_batch: SQLite cannot ALTER most things, batch mode rebuilds tables.
        context.configure(connection=connection, target_metadata=target_metadata,
                          render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
