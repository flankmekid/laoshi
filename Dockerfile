FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.12.3 /uv /usr/local/bin/uv

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH" \
    LAOSHI_DATA_DIR=/data \
    HF_HOME=/models/hf \
    MODELSCOPE_CACHE=/models/modelscope

# tzdata: the study day (daily new-card limit) rolls over at 04:00 in $TZ.
# ffmpeg: converts browser recordings (WebM/Opus, MP4/AAC) to 16 kHz WAV for speech-to-text.
# sqlite3: for manual inspection and restore of backups.
RUN apt-get update && apt-get install -y --no-install-recommends tzdata ffmpeg sqlite3 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first, for layer caching. The voice extra pulls CPU-only PyTorch,
# FunASR (SenseVoice) and Kokoro. Model weights are NOT baked in: they download on
# first start into the /models volume.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra voice --no-install-project

COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app

RUN useradd --uid 1000 --create-home laoshi \
 && mkdir -p /data /models /backups \
 && chown laoshi /data /models /backups
USER laoshi
VOLUME ["/data", "/models", "/backups"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=4).status==200 else 1)"

# Apply migrations, then serve. One worker: the speech models live in this process.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
