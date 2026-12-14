import json

import httpx

from app.services.speech import AudioStore, SpeechService


async def test_tts_reuses_cached_audio_for_the_same_text_and_voice(tmp_path):
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        return httpx.Response(
            200,
            content=b"RIFF0000WAVE",
            headers={"content-type": "audio/wav"},
        )

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    speech = SpeechService(
        stt_url="",
        tts_url="http://tts.test",
        store=AudioStore(tmp_path),
        enabled=True,
        http=http,
    )
    try:
        first = await speech.tts(text="你好, let's practise!", voice_id="voice-a")
        second = await speech.tts(text="你好, let's practise!", voice_id="voice-a")
        other_voice = await speech.tts(text="你好, let's practise!", voice_id="voice-b")
    finally:
        await speech.aclose()

    assert first == second
    assert other_voice != first
    # One synthesis for the cached pair, one for the different voice.
    assert len(calls) == 2
    assert calls[0]["text"] == "你好, let's practise!"
