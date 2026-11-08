"""Holds the speech engines, loads them in the background, and caches synthesized audio.

Voice is enabled when the engine packages are installed and LAOSHI_VOICE is not "off".
"""

import asyncio
import importlib.util
import logging
import os
import threading
import time
from pathlib import Path

from app.speech.base import SpeechError, SpeechToText, TextToSpeech

log = logging.getLogger("laoshi.voice")


class VoiceService:
    def __init__(self, stt: SpeechToText | None, tts: TextToSpeech | None, audio_dir: Path):
        self.stt = stt
        self.tts = tts
        self.audio_dir = audio_dir
        (audio_dir / "rec").mkdir(parents=True, exist_ok=True)
        (audio_dir / "tts").mkdir(parents=True, exist_ok=True)
        self.state = "off" if stt is None or tts is None else "loading"
        self.error = ""
        self._ready = threading.Event()
        self._pending: dict[str, asyncio.Task] = {}

    @property
    def enabled(self) -> bool:
        return self.state in ("loading", "ready")

    def start_loading(self) -> None:
        if self.state != "loading":
            return
        threading.Thread(target=self._load, name="voice-load", daemon=True).start()

    def _load(self) -> None:
        t0 = time.perf_counter()
        try:
            self.stt.load()
            self.tts.load()
            # Warm up: the first synthesis also builds the Mandarin G2P dictionaries.
            self.tts.synthesize("你好。")
            self.state = "ready"
            log.info("voice ready in %.1fs (stt=%s, tts=%s)", time.perf_counter() - t0,
                     self.stt.name, self.tts.name)
        except Exception as e:  # noqa: BLE001
            self.state, self.error = "error", str(e)
            log.exception("voice failed to load")
        finally:
            self._ready.set()

    async def wait_ready(self, timeout: float = 180.0) -> None:
        if self.state == "off":
            raise SpeechError("voice is turned off on the server")
        if not self._ready.is_set():
            await asyncio.to_thread(self._ready.wait, timeout)
        if self.state != "ready":
            raise SpeechError(f"voice is not available ({self.error or self.state})")

    async def transcribe(self, wav: Path) -> str:
        await self.wait_ready()
        return await asyncio.to_thread(self.stt.transcribe, wav)

    # --- synthesized audio, cached as files by key (e.g. "turn-12", "shadow-3") ---

    def tts_path(self, key: str) -> Path:
        return self.audio_dir / "tts" / f"{key}.wav"

    def start_tts(self, key: str, text: str, voice: str | None) -> None:
        """Begin synthesis now (e.g. right after the LLM answers) so the audio is ready or
        nearly ready by the time the browser asks for it."""
        if key in self._pending or self.tts_path(key).exists() or not self.enabled:
            return
        self._pending[key] = asyncio.create_task(self._synthesize_to_file(key, text, voice))

    async def get_tts(self, key: str, text: str, voice: str | None) -> Path:
        path = self.tts_path(key)
        if path.exists():
            return path
        self.start_tts(key, text, voice)
        task = self._pending.get(key)
        if task is None:
            raise SpeechError("voice is not available")
        await task
        return path

    async def _synthesize_to_file(self, key: str, text: str, voice: str | None) -> None:
        try:
            await self.wait_ready()
            t0 = time.perf_counter()
            wav = await asyncio.to_thread(self.tts.synthesize, text, voice)
            path = self.tts_path(key)
            tmp = path.with_suffix(".tmp")
            tmp.write_bytes(wav)
            tmp.replace(path)
            log.info("timing tts key=%s chars=%d %.0fms", key, len(text), (time.perf_counter() - t0) * 1000)
        finally:
            self._pending.pop(key, None)


def build_voice_service(audio_dir: Path) -> VoiceService:
    if os.environ.get("LAOSHI_VOICE", "on").lower() in ("off", "0", "false"):
        log.info("voice disabled by LAOSHI_VOICE")
        return VoiceService(None, None, audio_dir)
    missing = [m for m in ("funasr", "kokoro", "torch") if importlib.util.find_spec(m) is None]
    if missing:
        log.warning("voice disabled: packages not installed (%s). Install with: uv sync --extra voice",
                    ", ".join(missing))
        return VoiceService(None, None, audio_dir)
    from app.speech.kokoro_tts import KokoroTTS
    from app.speech.sensevoice import SenseVoiceSTT

    threads = os.environ.get("LAOSHI_TORCH_THREADS")
    if threads:
        import torch

        torch.set_num_threads(int(threads))
    return VoiceService(SenseVoiceSTT(), KokoroTTS(), audio_dir)
