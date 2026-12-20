"""Verify voice routing without downloading models or contacting Edge."""

import io
import unittest
import wave
from unittest.mock import AsyncMock, call

from providers import EdgeProvider, KokoroProvider


class VoiceSelection(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        output = io.BytesIO()
        with wave.open(output, "wb") as writer:
            writer.setparams((1, 2, 24000, 0, "NONE", ""))
            writer.writeframes(bytes(32))
        self.wav = output.getvalue()

    async def test_mixed(self):
        for provider, zh, en in (
            (KokoroProvider(), "zm_yunxi", "af_bella"),
            (EdgeProvider(), "zh-CN-YunxiNeural", "en-US-GuyNeural"),
        ):
            provider.synthesize_one = AsyncMock(return_value=self.wav)
            await provider.synthesize("你好! Welcome", f"{zh}|{en}")
            self.assertEqual(provider.synthesize_one.await_args_list, [
                call("你好! ", zh, "zh"), call("Welcome", en, "en")
            ])
            self.assertEqual(provider.resolve_voice("en", zh), provider.defaults["en"])
            self.assertEqual(provider.resolve_voice("en", en), en)
            self.assertEqual(provider.resolve_voice("zh", en), provider.defaults["zh"])

    async def test_short_word(self):
        provider = EdgeProvider()
        provider.synthesize_one = AsyncMock(return_value=self.wav)
        await provider.synthesize("买", "zh-CN-YunxiNeural|en-US-GuyNeural")
        provider.synthesize_one.assert_awaited_once_with("买", "zh-CN-YunxiNeural", "zh", rate="-25%")
