# laoshi (老师)

Personal Mandarin tutor. Single user, runs on the homelab. See the build plan for scope.

## Run with Docker

Local test (publishes on 127.0.0.1:8000 only):

    docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

Production (no host port; served at https://laoshi.apocrypha.ro through cloudflared + Cloudflare Access, on the ThinkCentre):

    docker compose up -d --build

Migrations run automatically on container start (`alembic upgrade head`).
Data (SQLite file) lives in the `laoshi-data` volume at `/data`.

## Run without Docker (dev)

    uv sync
    uv run alembic upgrade head
    uv run uvicorn app.main:app --reload

Data goes to `./data/` (git-ignored). Tests: `uv run pytest`.

## Endpoints

- `/` home
- `/settings` settings (HSK level, new cards per day, English default, voice, LLM model)
- `/health` JSON health check (200 ok / 503 if the DB fails)
