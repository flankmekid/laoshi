from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi import Request
from psycopg import AsyncConnection
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool


class Database:
    def __init__(self, dsn: str) -> None:
        if not dsn:
            raise RuntimeError("DATABASE_URL is not set")
        self.pool = _pool(dsn, max_size=8)
        # Metering opens a second short connection while a request holds its own.
        # A separate pool keeps that from deadlocking when the main pool is full.
        self.meter_pool = _pool(dsn, max_size=2)

    async def open(self) -> None:
        await self.pool.open(wait=True)
        await self.meter_pool.open(wait=True)

    async def close(self) -> None:
        await self.pool.close()
        await self.meter_pool.close()


def _pool(dsn: str, *, max_size: int) -> AsyncConnectionPool:
    return AsyncConnectionPool(
        dsn,
        min_size=1,
        max_size=max_size,
        open=False,
        kwargs={
            "row_factory": dict_row,
            # Every statement commits unless a handler explicitly opens a transaction.
            "autocommit": True,
            # PgBouncer transaction pooling cannot keep server-side prepared statements.
            "prepare_threshold": None,
        },
        configure=_configure,
        check=AsyncConnectionPool.check_connection,
        timeout=30,
    )


async def _configure(conn: AsyncConnection) -> None:
    # pgvector may live in `extensions` (Supabase default) or `public`.
    await conn.execute("SET search_path TO public, extensions")


async def get_conn(request: Request) -> AsyncIterator[AsyncConnection]:
    async with request.app.state.db.pool.connection() as conn:
        yield conn
