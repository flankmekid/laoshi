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
            (KokoroProvider(), "zf_xiaoyi", "af_bella"),
            (EdgeProvider(), "zh-CN-XiaoyiNeural", "en-US-JennyNeural"),
        ):
            provider.synthesize_one = AsyncMock(return_value=self.wav)
            await provider.synthesize("你好! Welcome", f"{zh}|{en}")
            self.assertEqual(provider.synthesize_one.await_args_list, [
                call("你好! ", zh, "zh"), call("Welcome", en, "en")
            ])
            self.assertEqual(provider.resolve_voice("en", zh), provider.defaults["en"])
            self.assertEqual(provider.resolve_voice("en", en), en)
            self.assertEqual(provider.resolve_voice("zh", en), provider.defaults["zh"])

    def test_removed_voice_uses_default(self):
        provider = KokoroProvider()
        self.assertEqual(provider.resolve_voice("zh", "zm_yunxi|am_adam"), provider.defaults["zh"])
        self.assertEqual(provider.resolve_voice("en", "zm_yunxi|am_adam"), provider.defaults["en"])

    def test_story_roles_are_distinct_and_leave_teacher_defaults_alone(self):
        for provider in (KokoroProvider(), EdgeProvider()):
            ids = {provider.resolve_voice("zh", role) for role in
                   (None, "story:haoran", "story:ning", "story:grandma")}
            self.assertEqual(len(ids), 4)
            self.assertEqual(provider.resolve_voice("en", "story:ning"), provider.defaults["en"])

    async def test_short_word(self):
        provider = EdgeProvider()
        provider.synthesize_one = AsyncMock(return_value=self.wav)
        await provider.synthesize("买", "zh-CN-XiaoyiNeural|en-US-JennyNeural")
        provider.synthesize_one.assert_awaited_once_with("买", "zh-CN-XiaoyiNeural", "zh", rate="-25%")
