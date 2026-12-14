from pathlib import Path

from app.prewarm_audio import audio_texts, prewarm
from app.services.speech import AudioStore, audio_cache_name


def test_audio_texts_include_words_and_examples_without_duplicates():
    rows = [
        {"hanzi": "爱", "example_zh": "我爱你。"},
        {"hanzi": "你", "example_zh": "我爱你。"},
        {"hanzi": "好", "example_zh": None},
    ]
    assert audio_texts(rows) == ["爱", "我爱你。", "你", "好"]


def test_audio_cache_name_depends_on_text_and_voice():
    first = audio_cache_name("你好", "zf_xiaobei", "local")
    assert first == audio_cache_name("你好", "zf_xiaobei", "local")
    assert first != audio_cache_name("你好", "zf_xiaoni", "local")
    assert first != audio_cache_name("你好", "zf_xiaobei", "edge")
    assert first.startswith("tts-") and first.endswith(".wav")


class FakeSpeech:
    def __init__(self, directory: Path) -> None:
        self.store = AudioStore(directory)
        self.calls: list[tuple[str, str | None, str]] = []

    async def tts(self, *, text: str, voice_id: str | None = None, provider: str = "local") -> str:
        self.calls.append((text, voice_id, provider))
        name = audio_cache_name(text, voice_id, provider)
        self.store.save(name, b"RIFF")
        return name


async def test_prewarm_skips_cached_files_so_it_is_resumable(tmp_path):
    speech = FakeSpeech(tmp_path)
    cached = audio_cache_name("你", "voice-a", "local")
    speech.store.save(cached, b"RIFF")

    counts = await prewarm(
        speech, ["我", "你", "好"], provider="local", voice_id="voice-a"
    )

    assert counts == {"total": 3, "cached": 1, "generated": 2, "failed": 0}
    assert [call[0] for call in speech.calls] == ["我", "好"]
