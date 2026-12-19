import io
import unittest
import wave
from unittest.mock import AsyncMock, patch

from providers import EdgeProvider


def clip():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams((1, 2, 24000, 0, "NONE", "NONE"))
        w.writeframes(b"\x01\x02" * 100)
    # ffmpeg outputs unknown lengths when writing to a pipe.
    raw = bytearray(buf.getvalue())
    raw[4:8] = raw[40:44] = b"\xff" * 4
    return bytes(raw)


class EdgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_short_tones_keep_all_samples(self):
        edge = EdgeProvider()
        edge.synthesize_one = AsyncMock(return_value=clip())
        for word in ("买", "卖", "看书", "图书馆", "公共汽车"):
            result = await edge.synthesize(word)
            self.assertEqual(edge.synthesize_one.call_args.kwargs["rate"], "-25%")
            with wave.open(io.BytesIO(result)) as reader:
                self.assertEqual(reader.readframes(reader.getnframes()),
                                 bytes(2880 * 2) + b"\x01\x02" * 100 + bytes(7200 * 2))

    async def test_sentence_and_mixed_segments_keep_normal_speed(self):
        edge = EdgeProvider()
        edge.synthesize_one = AsyncMock(return_value=clip())
        for sentence in ("我想买书。", "去。", "I like 看书", "我喜欢看书"):
            await edge.synthesize(sentence)
        self.assertEqual(edge.synthesize_one.call_count, 5)
        for call in edge.synthesize_one.call_args_list:
            self.assertEqual(call.kwargs.get("rate", "+0%"), "+0%")

    async def test_edge_only_never_falls_back_to_cloud(self):
        import app
        edge = AsyncMock()
        with patch.object(app.app.state, "providers", {"edge": edge}, create=True):
            with self.assertRaises(app.HTTPException) as error:
                await app.synthesize(app.SynthesizeRequest(text="买"))
            self.assertEqual(error.exception.status_code, 503)
            edge.synthesize.assert_not_awaited()
