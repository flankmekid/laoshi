"""SenseVoice-Small speech-to-text through FunASR, on CPU."""

import logging
import threading
import unicodedata
from pathlib import Path

from app.speech.base import SpeechError

log = logging.getLogger("laoshi.stt")


class SenseVoiceSTT:
    name = "sensevoice-small"

    def __init__(self, model_id: str = "FunAudioLLM/SenseVoiceSmall", hub: str = "hf"):
        self._model_id = model_id
        self._hub = hub
        self._model = None
        self._lock = threading.Lock()  # one inference at a time; the model is not re-entrant

    def load(self) -> None:
        if self._model is not None:
            return
        from funasr import AutoModel

        log.info("loading %s from %s", self._model_id, self._hub)
        self._model = AutoModel(model=self._model_id, hub=self._hub, device="cpu",
                                disable_update=True, disable_pbar=True, log_level="ERROR")

    def transcribe(self, wav_16k_mono: Path) -> str:
        from funasr.utils.postprocess_utils import rich_transcription_postprocess

        self.load()
        with self._lock:
            try:
                res = self._model.generate(input=str(wav_16k_mono), language="zh",
                                           use_itn=True, batch_size_s=60)
            except Exception as e:  # noqa: BLE001 - surface any engine failure as SpeechError
                raise SpeechError(f"speech recognition failed: {e}") from e
        if not res:
            return ""
        return clean_transcript(rich_transcription_postprocess(res[0].get("text", "")))


def clean_transcript(text: str) -> str:
    """SenseVoice marks emotion and events with emoji (😊, 🎼, ...); keep only the words."""
    kept = "".join(c for c in text if unicodedata.category(c) not in ("So", "Sk", "Cs", "Co"))
    return " ".join(kept.split())
