"""Engine-neutral speech interfaces. Swap an engine by implementing one of these."""

from pathlib import Path
from typing import Protocol


class SpeechError(RuntimeError):
    pass


class SpeechToText(Protocol):
    name: str

    def load(self) -> None:
        """Load model weights (slow; called once, off the event loop)."""

    def transcribe(self, wav_16k_mono: Path) -> str:
        """Return the Mandarin transcript (hanzi) of a 16 kHz mono WAV file."""


class TextToSpeech(Protocol):
    name: str
    voices: list[str]
    default_voice: str

    def load(self) -> None: ...

    def synthesize(self, text: str, voice: str | None = None) -> bytes:
        """Return a complete WAV file (bytes) speaking `text`."""
