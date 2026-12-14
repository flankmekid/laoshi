FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models/huggingface \
    TTS_PRELOAD=1

# ffmpeg converts edge-tts MP3 to 24 kHz WAV. espeak-ng is Kokoro's fallback English G2P.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
# CPU-only torch first, so pip does not pull a multi-GB CUDA build.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchaudio \
    && pip install --no-cache-dir -r requirements.txt

# Kokoro's English G2P needs this spaCy model. Without it, the package downloads it at runtime
# into a user directory that the running process cannot import, and English speech fails.
RUN pip install --no-cache-dir https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl

COPY app.py providers.py mix.py benchmark.py ./

RUN useradd --uid 1000 --create-home laoshi \
    && mkdir -p /models/huggingface \
    && chown -R laoshi:laoshi /models
USER laoshi

EXPOSE 8002
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8002"]
