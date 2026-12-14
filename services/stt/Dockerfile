FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models/huggingface \
    STT_MODEL_DIR=/models/whisper

# ffmpeg is a safety net for browser audio formats; faster-whisper can usually decode
# WebM/Opus and MP4/AAC itself through PyAV.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py benchmark.py ./
RUN useradd --uid 1000 --create-home laoshi \
    && mkdir -p /models/whisper /models/huggingface \
    && chown -R laoshi:laoshi /models
USER laoshi

EXPOSE 8001
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8001"]
