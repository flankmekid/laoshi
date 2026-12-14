"""Apply supabase/migrations/*.sql with a small tracking table."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import psycopg

from app.config import get_settings

log = logging.getLogger("laoshi.migrate")

TRACKING_TABLE = "public.laoshi_migrations"


def apply_migrations(dsn: str, migrations_dir: Path) -> list[str]:
    if not dsn:
        raise RuntimeError("DATABASE_URL is not set")
    files = sorted(Path(migrations_dir).glob("*.sql"))
    if not files:
        log.warning("no migrations found in %s", migrations_dir)
        return []

    with psycopg.connect(dsn, autocommit=False) as conn:
        conn.execute(
            f"create table if not exists {TRACKING_TABLE} ("
            "name text primary key, applied_at timestamptz not null default now())"
        )
        conn.commit()
        applied = {row[0] for row in conn.execute(f"select name from {TRACKING_TABLE}")}
        newly_applied: list[str] = []
        for file in files:
            if file.name in applied:
                continue
            sql = file.read_text(encoding="utf-8")
            log.info("applying migration %s", file.name)
            try:
                with conn.transaction():
                    conn.execute(sql)
                    conn.execute(
                        f"insert into {TRACKING_TABLE} (name) values (%s)", (file.name,)
                    )
            except Exception as e:
                raise RuntimeError(f"migration failed: {file.name}: {e}") from e
            newly_applied.append(file.name)
        return newly_applied


def main() -> int:
    settings = get_settings()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    names = apply_migrations(settings.database_url, settings.migrations_dir)
    print("applied: " + (", ".join(names) if names else "nothing new"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
