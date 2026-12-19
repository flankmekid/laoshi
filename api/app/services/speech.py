"""Client for the STT/TTS services plus the TTS audio cache."""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path

import httpx

log = logging.getLogger("laoshi.speech")

_PRIVATE_NAME = re.compile(r"^u[0-9a-f]{32}-")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,120}$")


def audio_cache_name(
    text: str,
    voice_id: str | None = None,
    provider: str = "local",
    owner: str | None = None,
) -> str:
    """Cache name for a text/voice/provider combination (text hash + voice id).

    Audio of private text carries its owner, so only that account can load it.
    Dictionary audio has no owner and is shared.
    """
    # Bypass old short recordings without invalidating the local dictionary.
    variant = "edge-word-v2" if provider == "edge" and len(text) <= 4 else provider
    key = hashlib.sha256(
        f"{variant}\x00{voice_id or ''}\x00{text}".encode("utf-8")
    ).hexdigest()[:32]
    return f"u{owner.replace('-', '')}-{key}.wav" if owner else f"tts-{key}.wav"


def audio_url(name: str) -> str:
    return f"/api/audio/{name}"


class SpeechError(RuntimeError):
    pass


class AudioStore:
    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def safe_name(name: str) -> str | None:
        if not _SAFE_NAME.fullmatch(name or "") or ".." in name:
            return None
        return name

    def path(self, name: str) -> Path | None:
        safe = self.safe_name(name)
        if safe is None:
            return None
        return self.directory / safe

    def save(self, name: str, content: bytes) -> None:
        safe = self.safe_name(name)
        if safe is None:
            raise ValueError("unsafe audio file name")
        target = self.directory / safe
        temp = target.with_suffix(target.suffix + ".tmp")
        temp.write_bytes(content)
        temp.replace(target)

    @staticmethod
    def readable_by(name: str, user_id: str) -> bool:
        """Recordings from before V2 have no owner in their name and stay readable."""
        return not _PRIVATE_NAME.match(name) or name.startswith(f"u{user_id.replace('-', '')}-")

    def delete_private(self, user_id: str, name: str) -> None:
        path = self.path(name)
        if path is not None and _PRIVATE_NAME.match(name) and self.readable_by(name, user_id):
            path.unlink(missing_ok=True)

    def read(self, name: str) -> bytes | None:
        path = self.path(name)
        if path is None or not path.exists():
            return None
        return path.read_bytes()


async def audio_url_or_none(
    speech: "SpeechService",
    *,
    text: str,
    character: dict,
    settings: dict,
    owner: str,
) -> str | None:
    """Synthesize when the user turned voice on; never fail the turn because of it."""
    if not settings.get("voice_enabled") or not text.strip():
        return None
    try:
        name = await speech.tts(
            text=text,
            voice_id=character.get("voice_id"),
            provider=settings.get("tts_provider") or "local",
            owner=owner,
        )
    except SpeechError as e:
        log.warning("TTS skipped: %s", e)
        return None
    return audio_url(name)


class SpeechService:
    def __init__(
        self,
        *,
        stt_url: str,
        tts_url: str,
        store: AudioStore,
        enabled: bool = True,
        http: httpx.AsyncClient | None = None,
    ) -> None:
        self.stt_url = stt_url.rstrip("/")
        self.tts_url = tts_url.rstrip("/")
        self.store = store
        self.enabled = enabled
        self._http = http or httpx.AsyncClient(timeout=180)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def health(self) -> dict:
        result: dict = {"stt": "off", "tts": "off"}
        for key, url in (("stt", self.stt_url), ("tts", self.tts_url)):
            if not url:
                continue
            try:
                response = await self._http.get(f"{url}/health", timeout=3)
                result[key] = _health_status(response)
            except httpx.HTTPError:
                result[key] = "unreachable"
        return result

    async def service_status(self) -> dict:
        """Per-service status and selectable providers, for the Customize page."""
        if not self.enabled:
            return {
                "enabled": False,
                "stt": {"status": "off", "providers": []},
                "tts": {"status": "off", "providers": []},
            }
        return {
            "enabled": True,
            "stt": await self._probe(self.stt_url, default_provider="local"),
            "tts": await self._probe(self.tts_url),
        }

    async def _probe(self, url: str, default_provider: str | None = None) -> dict:
        if not url:
            return {"status": "off", "providers": []}
        try:
            response = await self._http.get(f"{url}/health", timeout=5)
        except httpx.HTTPError:
            return {"status": "unreachable", "providers": []}
        data: dict = {}
        try:
            parsed = response.json()
            if isinstance(parsed, dict):
                data = parsed
        except ValueError:
            pass
        status = data.get("status") or (
            "ok" if response.status_code == 200 else f"http {response.status_code}"
        )
        raw = data.get("providers")
        if isinstance(raw, dict):
            providers = [
                name
                for name, state in raw.items()
                if state not in ("unavailable", "error")
            ]
        elif isinstance(raw, list):
            providers = [str(name) for name in raw]
        elif response.status_code == 200 and default_provider:
            providers = [default_provider]
        else:
            providers = []
        return {"status": status, "providers": providers}

    async def stt(
        self,
        *,
        audio: bytes,
        filename: str,
        content_type: str,
        provider: str = "local",
        language: str = "zh",
    ) -> dict:
        if not self.enabled or not self.stt_url:
            raise SpeechError("speech-to-text is switched off")
        try:
            response = await self._http.post(
                f"{self.stt_url}/transcribe",
                files={"file": (filename or "audio.webm", audio, content_type or "application/octet-stream")},
                data={"provider": provider, "language": language},
                timeout=180,
            )
        except httpx.HTTPError as e:
            raise SpeechError("speech-to-text service is unreachable") from e
        if response.status_code >= 400:
            detail = _detail(response)
            raise SpeechError(f"speech-to-text failed: {detail}")
        try:
            payload = response.json()
        except ValueError as e:
            raise SpeechError("speech-to-text returned invalid JSON") from e
        words = payload.get("words")
        return {
            "text": str(payload.get("text") or "").strip(),
            "words": words if isinstance(words, list) else [],
        }

    async def tts(
        self,
        *,
        text: str,
        voice_id: str | None = None,
        provider: str = "local",
        owner: str | None = None,
    ) -> str:
        """Synthesize (or reuse cached) audio; returns the stored file name."""
        if not self.enabled or not self.tts_url:
            raise SpeechError("text-to-speech is switched off")
        text = text.strip()
        if not text:
            raise SpeechError("no text to speak")
        name = audio_cache_name(text, voice_id, provider, owner)
        if self.store.read(name) is not None:
            return name
        try:
            response = await self._http.post(
                f"{self.tts_url}/synthesize",
                json={"text": text, "voice_id": voice_id, "provider": provider},
                timeout=180,
            )
        except httpx.HTTPError as e:
            raise SpeechError("text-to-speech service is unreachable") from e
        if response.status_code >= 400:
            raise SpeechError(f"text-to-speech failed: {_detail(response)}")
        content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if content_type not in {"audio/wav", "audio/x-wav", "audio/wave"}:
            raise SpeechError(f"text-to-speech returned unexpected content type {content_type!r}")
        if not response.content:
            raise SpeechError("text-to-speech returned no audio")
        self.store.save(name, response.content)
        return name

    async def voice_catalog(self, provider: str | None = None) -> dict:
        """TTS voices plus the provider ids the service supports."""
        if not self.enabled or not self.tts_url:
            return {"voices": [], "providers": []}
        params = {"provider": provider} if provider else None
        try:
            response = await self._http.get(f"{self.tts_url}/voices", params=params, timeout=10)
        except httpx.HTTPError:
            return {"voices": [], "providers": []}
        if response.status_code >= 400:
            return {"voices": [], "providers": []}
        try:
            data = response.json()
        except ValueError:
            return {"voices": [], "providers": []}
        if isinstance(data, list):
            return {"voices": data, "providers": []}
        voices = data.get("voices")
        providers = data.get("providers")
        return {
            "voices": voices if isinstance(voices, list) else [],
            "providers": providers if isinstance(providers, list) else [],
        }

    async def voices(self, provider: str | None = None) -> list[dict]:
        return (await self.voice_catalog(provider))["voices"]


def _detail(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            return str(data.get("detail") or data.get("error") or "")[:300]
    except ValueError:
        pass
    return response.text[:300]


def _health_status(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict) and isinstance(data.get("status"), str):
            return data["status"]
    except ValueError:
        pass
    return "ok" if response.status_code == 200 else f"http {response.status_code}"
