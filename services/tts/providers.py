"""TTS providers. Every one implements the same `synthesize(text, voice_id)` interface."""

from __future__ import annotations

import asyncio
import io
import logging
import os
import re
import threading
import wave
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

from mix import concat_wav, split_by_language

log = logging.getLogger("laoshi.tts")

SAMPLE_RATE = 24_000
GRANDMA = {"story:grandma", "story:grandma:v2"}


class TTSError(RuntimeError):
    pass


# Yue, the tutor, is a woman, so the catalogs list only female voices.
@dataclass(frozen=True)
class Voice:
    id: str
    name: str
    provider: str
    language: str  # "zh" or "en"
    description: str

    def to_dict(self) -> dict:
        return asdict(self)


class TTSProvider(ABC):
    name = ""
    voices: list[Voice] = []
    defaults: dict[str, str] = {}

    def __init__(self) -> None:
        self._by_id = {voice.id: voice for voice in self.voices}

    def resolve_voice(self, language: str, requested: str | None) -> str:
        # Story roles are separate from the learner's selectable teacher voices.
        if language == "zh" and requested == "story:haoran":
            return "zm_yunxi" if self.name == "local" else "zh-CN-YunxiNeural"
        if language == "zh" and requested == "story:ning":
            return "zf_xiaoyi" if self.name == "local" else "zh-CN-XiaoyiNeural"
        if language == "zh" and requested in GRANDMA:
            return "zf_xiaobei" if self.name == "local" else "zh-CN-XiaoxiaoNeural"
        # A saved choice can contain one ID (legacy) or a Mandarin|English pair.
        for candidate in (requested or "").split("|", 1):
            voice = self._by_id.get(candidate)
            if voice is not None and voice.language == language:
                return voice.id
        return self.defaults.get(language) or self.voices[0].id

    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        segments = split_by_language(text)
        if not segments:
            raise TTSError("no speakable text")
        parts: list[bytes] = []
        for language, segment in segments:
            voice = self.resolve_voice(language, voice_id)
            if language == "zh" and voice_id in GRANDMA:
                parts.append(await self.synthesize_grandma(segment, voice))
            else:
                parts.append(await self.synthesize_one(segment, voice, language))
        return concat_wav(parts)

    async def synthesize_grandma(self, text: str, voice: str) -> bytes:
        return await self.synthesize_one(text, voice, "zh")

    async def load(self) -> None:
        return None

    @abstractmethod
    async def synthesize_one(self, text: str, voice_id: str, language: str) -> bytes:
        raise NotImplementedError


def _wav_bytes(samples, rate: int = SAMPLE_RATE) -> bytes:
    import numpy as np

    audio = np.asarray(samples, dtype=np.float32)
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767.0).astype(np.int16).tobytes()
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(pcm)
    return output.getvalue()


class KokoroProvider(TTSProvider):
    """Local Kokoro-82M. Mixed sentences switch voices per language run."""

    name = "local"
    defaults = {"zh": "zf_xiaoxiao", "en": "af_heart"}
    voices = [
        Voice("zf_xiaoxiao", "Xiaoxiao", "local", "zh", "Even and steady"),
        Voice("zf_xiaobei", "Xiaobei", "local", "zh", "Animated, medium pitch"),
        Voice("zf_xiaoni", "Xiaoni", "local", "zh", "Animated, a little quicker"),
        Voice("zf_xiaoyi", "Xiaoyi", "local", "zh", "High and bright"),
        Voice("af_heart", "Heart", "local", "en", "American, natural, best quality"),
        Voice("af_bella", "Bella", "local", "en", "American, bright and crisp"),
        Voice("af_sarah", "Sarah", "local", "en", "American, clear, unhurried"),
        Voice("af_aoede", "Aoede", "local", "en", "American, soft, medium pitch"),
        Voice("af_nova", "Nova", "local", "en", "American, low and mellow"),
        Voice("af_alloy", "Alloy", "local", "en", "American, deep and smooth"),
        Voice("af_kore", "Kore", "local", "en", "American, deep, expressive"),
        Voice("af_sky", "Sky", "local", "en", "American, low and soft"),
        Voice("af_nicole", "Nicole", "local", "en", "American, slow whisper"),
        Voice("bf_emma", "Emma", "local", "en", "British, crisp and even"),
        Voice("bf_isabella", "Isabella", "local", "en", "British, higher, even"),
    ]

    def __init__(self, speed: float | None = None) -> None:
        super().__init__()
        self.repo_id = os.getenv("KOKORO_MODEL", "hexgrad/Kokoro-82M")
        self.speed = float(speed if speed is not None else os.getenv("KOKORO_SPEED", "0.95"))
        self._pipelines: dict[str, object] = {}
        self._load_lock = threading.Lock()
        self._synth_lock = threading.Lock()

    def _get_pipeline(self, language: str):
        pipeline = self._pipelines.get(language)
        if pipeline is not None:
            return pipeline
        with self._load_lock:
            pipeline = self._pipelines.get(language)
            if pipeline is not None:
                return pipeline
            from kokoro import KPipeline

            lang_code = "z" if language == "zh" else "a"
            log.info("loading Kokoro pipeline %s", lang_code)
            pipeline = KPipeline(lang_code=lang_code, repo_id=self.repo_id, device="cpu")
            self._pipelines[language] = pipeline
            return pipeline

    def _synthesize_sync(self, text: str, voice_id: str, language: str, pace: float = 1.0) -> bytes:
        import numpy as np

        pipeline = self._get_pipeline(language)
        chunks = []
        with self._synth_lock:
            for result in pipeline(text, voice=voice_id, speed=self.speed * pace):
                audio = getattr(result, "audio", None)
                if audio is None:
                    continue
                if hasattr(audio, "detach"):
                    audio = audio.detach().cpu().numpy()
                chunks.append(np.asarray(audio, dtype=np.float32).reshape(-1))
        if not chunks:
            raise TTSError("Kokoro produced no audio")
        gap = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)
        joined = np.concatenate([part for chunk in chunks for part in (chunk, gap)][:-1])
        return _wav_bytes(joined)

    async def load(self) -> None:
        await asyncio.to_thread(self._load_both)

    def _load_both(self) -> None:
        for language in ("zh", "en"):
            self._get_pipeline(language)
        # Warm up the Mandarin G2P dictionaries so the first real reply is not the slow one.
        try:
            self._synthesize_sync("你好。", self.defaults["zh"], "zh")
        except Exception:  # noqa: BLE001
            log.warning("Kokoro warm-up failed", exc_info=True)

    async def synthesize_one(self, text: str, voice_id: str, language: str) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, voice_id, language)

    async def synthesize_grandma(self, text: str, voice: str) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, voice, "zh", 0.92)


class EdgeProvider(TTSProvider):
    """Cloud fallback through edge-tts. Output is converted to 24 kHz mono WAV with ffmpeg."""

    name = "edge"
    defaults = {"zh": "zh-CN-XiaoxiaoNeural", "en": "en-US-AriaNeural"}
    voices = [
        Voice("zh-CN-XiaoxiaoNeural", "Xiaoxiao", "edge", "zh", "Warm, standard Mandarin"),
        Voice("zh-CN-XiaoyiNeural", "Xiaoyi", "edge", "zh", "Lively, standard Mandarin"),
        Voice("zh-TW-HsiaoChenNeural", "HsiaoChen", "edge", "zh", "Friendly, Taiwanese accent"),
        Voice("zh-TW-HsiaoYuNeural", "HsiaoYu", "edge", "zh", "Friendly, slower, Taiwanese accent"),
        Voice("zh-CN-liaoning-XiaobeiNeural", "Xiaobei", "edge", "zh", "Humorous, Northeastern dialect"),
        Voice("zh-CN-shaanxi-XiaoniNeural", "Xiaoni", "edge", "zh", "Bright, Shaanxi dialect, nonstandard tones"),
        Voice("en-US-AriaNeural", "Aria", "edge", "en", "American, confident"),
        Voice("en-US-JennyNeural", "Jenny", "edge", "en", "American, considerate, comforting"),
        Voice("en-US-AvaNeural", "Ava", "edge", "en", "American, expressive, caring"),
        Voice("en-US-EmmaNeural", "Emma", "edge", "en", "American, cheerful, conversational"),
        Voice("en-US-MichelleNeural", "Michelle", "edge", "en", "American, friendly, pleasant"),
        Voice("en-GB-SoniaNeural", "Sonia", "edge", "en", "British"),
        Voice("en-GB-HollieNeural", "Hollie", "edge", "en", "British, friendly"),
        Voice("en-IE-EmilyNeural", "Emily", "edge", "en", "Irish, friendly"),
        Voice("en-AU-NatashaNeural", "Natasha", "edge", "en", "Australian, friendly"),
        Voice("en-NZ-MollyNeural", "Molly", "edge", "en", "New Zealand, friendly"),
        Voice("en-CA-ClaraNeural", "Clara", "edge", "en", "Canadian, friendly"),
        Voice("en-IN-NeerjaNeural", "Neerja", "edge", "en", "Indian, friendly"),
        Voice("en-SG-LunaNeural", "Luna", "edge", "en", "Singaporean, friendly"),
        Voice("en-ZA-LeahNeural", "Leah", "edge", "en", "South African, friendly"),
    ]

    async def synthesize(self, text: str, voice_id: str | None = None) -> bytes:
        if voice_id in GRANDMA:
            return await super().synthesize(text, voice_id)
        # Classify the full request, never a Chinese fragment inside mixed speech.
        word = text.strip()
        if not re.fullmatch(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]{1,4}", word):
            return await super().synthesize(text, voice_id)
        voice = self.resolve_voice("zh", voice_id)
        wav = await self.synthesize_one(word, voice, "zh", rate="-25%")
        # Give playback devices time to open and drain without altering the pitch.
        with wave.open(io.BytesIO(wav), "rb") as reader:
            samples = reader.readframes(reader.getnframes())
            if not samples:
                raise TTSError("empty word recording")
            output = io.BytesIO()
            with wave.open(output, "wb") as writer:
                # Pipe headers can report 0xffffffff bytes. Recompute the size.
                writer.setnchannels(reader.getnchannels())
                writer.setsampwidth(reader.getsampwidth())
                writer.setframerate(reader.getframerate())
                ms = reader.getframerate() * reader.getnchannels() * reader.getsampwidth() // 1000
                writer.writeframes(bytes(120 * ms) + samples + bytes(300 * ms))
            return output.getvalue()

    async def synthesize_grandma(self, text: str, voice: str) -> bytes:
        return await self.synthesize_one(text, voice, "zh", rate="-8%", pitch="-14Hz")

    async def synthesize_one(
        self, text: str, voice_id: str, language: str, *, rate: str = "+0%", pitch: str = "+0Hz"
    ) -> bytes:
        try:
            import edge_tts
        except Exception as e:  # noqa: BLE001
            raise TTSError("edge-tts is not installed") from e

        communicate = edge_tts.Communicate(text, voice_id, rate=rate, pitch=pitch)
        audio = bytearray()
        try:
            async for chunk in communicate.stream():
                if chunk.get("type") == "audio":
                    audio.extend(chunk.get("data", b""))
        except Exception as e:  # noqa: BLE001
            raise TTSError(f"cloud TTS request failed: {e}") from e
        if not audio:
            raise TTSError("cloud TTS produced no audio")
        return await _mp3_to_wav(bytes(audio))


async def _mp3_to_wav(mp3: bytes) -> bytes:
    try:
        process = await asyncio.create_subprocess_exec(
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(SAMPLE_RATE),
            "-f",
            "wav",
            "-acodec",
            "pcm_s16le",
            "pipe:1",
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as e:
        raise TTSError("ffmpeg is required for the cloud TTS provider") from e
    stdout, stderr = await process.communicate(mp3)
    if process.returncode != 0 or not stdout:
        detail = stderr.decode("utf-8", "replace")[:300]
        raise TTSError(f"ffmpeg could not convert the cloud audio: {detail}")
    return stdout
