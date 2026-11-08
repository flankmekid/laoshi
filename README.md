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

## CSV format

Header row with any of: `hanzi`/`simplified`/`word`, `pinyin` (optional), `english`/`meaning`/`definition`,
`hsk`/`hsk_level`/`level` (optional). Comma, tab or semicolon. UTF-8 or GB18030.
Without a header, columns are read as `hanzi,pinyin,english,hsk_level`.
Blank pinyin is filled by pypinyin; tone numbers become tone marks. Duplicates (same hanzi and pinyin) are skipped.

## Review rules

Due reviews first, then new cards (lowest HSK level first) up to the daily limit in Settings,
then learning cards due in the next 20 minutes. The study day rolls over at 04:00 in `TZ`.
Scheduler: py-fsrs (FSRS-6) with default parameters and 90% target retention.

## Endpoints

- `/` home
- `/import` CSV import of word lists (try `samples/hsk1-sample.csv`)
- `/words` word list with live search (hanzi, toneless pinyin like `nihao`, or English) and HSK filter
- `/review` FSRS flashcards. Keys: space = show answer, 1-4 = Again/Hard/Good/Easy
- `/settings` settings (HSK level, new cards per day, English default, voice, LLM model)
- `/health` JSON health check (200 ok / 503 if the DB fails)
