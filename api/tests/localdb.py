"""A throwaway Postgres with the parts of Supabase that the migrations expect.

Used by the test suite and by scripts/dev_stack.py. It never reads the project .env.
"""

from __future__ import annotations

import shutil
from importlib.resources import files
from pathlib import Path

import pgserver
import psycopg

from app.seed_words import _copy_rows, apply_frequency, load_frequency, load_hsk

SUPABASE_STUB = """
create schema if not exists auth;
create schema if not exists extensions;
do $$ begin
    if not exists (select 1 from pg_roles where rolname = 'authenticated') then
        create role authenticated nologin;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'anon') then
        create role anon nologin;
    end if;
end $$;
create table if not exists auth.users (
    id uuid primary key,
    aud text, role text, email text,
    created_at timestamptz default now(), updated_at timestamptz default now()
);
create or replace function auth.uid() returns uuid language sql stable as
$$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
grant usage on schema auth, public to authenticated, anon;
"""


def _install_time_zones() -> None:
    """The pgserver Windows build ships without the time zone files that real Postgres has."""
    share = Path(pgserver.__file__).parent / "pginstall" / "share" / "postgresql"
    if share.exists() and not (share / "timezone").exists():
        shutil.copytree(str(files("tzdata") / "zoneinfo"), share / "timezone")


def start(data_dir: Path) -> tuple[pgserver.PostgresServer, str]:
    _install_time_zones()
    server = pgserver.get_server(data_dir, cleanup_mode="stop")
    return server, server.get_uri()


def database_uri(server_uri: str, name: str) -> str:
    base, _, query = server_uri.partition("?")
    return base.rsplit("/", 1)[0] + f"/{name}" + (f"?{query}" if query else "")


def create_database(server_uri: str, name: str) -> str:
    """Make an empty database with the Supabase stubs, and return its URI."""
    with psycopg.connect(server_uri, autocommit=True) as conn:
        conn.execute(f'drop database if exists "{name}" with (force)')
        conn.execute(f'create database "{name}"')
    uri = database_uri(server_uri, name)
    with psycopg.connect(uri, autocommit=True) as conn:
        conn.execute(SUPABASE_STUB)
    return uri


def seed_hsk(uri: str, data_dir: Path) -> None:
    """Seed only the HSK words. CC-CEDICT adds over a minute and no test needs it."""
    ranks = load_frequency(data_dir / "subtlex_ch_words.txt.gz")
    rows = apply_frequency(
        load_hsk(data_dir / "hsk3_words.json"), ranks, max(ranks.values()) + 1
    )
    with psycopg.connect(uri) as conn:
        _copy_rows(conn, rows)
