FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.3 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    HF_HOME=/models/huggingface \
    AUTO_MIGRATE=false \
    SEED_ON_START=false

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates tzdata libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 1000 --create-home laoshi \
    && mkdir -p /srv/laoshi/api/var /models/huggingface

# Mirror the repo layout (api/app, data/hsk, supabase/migrations) because app/config.py
# resolves those paths from the package location.
WORKDIR /srv/laoshi/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev --extra embeddings

COPY api/app ./app
WORKDIR /srv/laoshi
COPY supabase ./supabase
COPY data/hsk ./data/hsk
RUN chown -R laoshi:laoshi /srv/laoshi /models

USER laoshi
WORKDIR /srv/laoshi/api
EXPOSE 8000

CMD ["sh", "-c", "python -m app.migrate && python -m app.seed_words && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
