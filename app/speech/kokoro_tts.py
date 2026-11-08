"""Kokoro-82M text-to-speech with Mandarin voices, on CPU."""

import logging
import threading

from app.speech.audio import wav_bytes
from app.speech.base import SpeechError

log = logging.getLogger("laoshi.tts")

SAMPLE_RATE = 24_000
MANDARIN_VOICES = ["zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi",
                   "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang"]


class KokoroTTS:
    name = "kokoro-82m"
    voices = MANDARIN_VOICES
    default_voice = "zf_xiaoxiao"

    def __init__(self, repo_id: str = "hexgrad/Kokoro-82M", speed: float = 0.9):
        self._repo_id = repo_id
        self._speed = speed  # a little slower than native speed suits a learner
        self._pipeline = None
        self._lock = threading.Lock()

    def load(self) -> None:
        if self._pipeline is not None:
            return
        from kokoro import KPipeline

        log.info("loading %s", self._repo_id)
        self._pipeline = KPipeline(lang_code="z", repo_id=self._repo_id, device="cpu")

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        import numpy as np

        self.load()
        voice = voice if voice in self.voices else self.default_voice
        chunks = []
        with self._lock:
            try:
                for result in self._pipeline(text, voice=voice, speed=self._speed):
                    audio = result.audio
                    if audio is not None:
                        chunks.append(audio.detach().cpu().numpy() if hasattr(audio, "detach") else audio)
            except Exception as e:  # noqa: BLE001
                raise SpeechError(f"speech synthesis failed: {e}") from e
        if not chunks:
            raise SpeechError("speech synthesis produced no audio")
        # A short pause between sentence chunks sounds more natural than a hard join.
        gap = np.zeros(int(SAMPLE_RATE * 0.12), dtype=np.float32)
        joined = np.concatenate([x for c in chunks for x in (c, gap)][:-1])
        return wav_bytes(joined, SAMPLE_RATE)
