# TTS service

One interface for every voice: `synthesize(text, voice_id) -> WAV`. The API talks to this
service over HTTP and caches audio by `hash(provider, voice, text)`.

## Providers

| Provider | Engine | Notes |
|---|---|---|
| `local` | Kokoro-82M on CPU | Chinese + English voice sets. Default. |
| `edge` | edge-tts (Microsoft cloud neural voices) | Cloud fallback. Needs internet and `ffmpeg`. |

A character has one `voice_id`. A mixed sentence is split into Chinese and English runs. Each
run uses the selected voice if it is for that language, otherwise that provider's default for
the other language. So a Chinese voice reads English runs with the default English voice
(`af_heart` for local, `en-US-AriaNeural` for edge) and vice versa. This avoids the common
problem of a Chinese voice mangling English.

Kokoro's model and voice packs download on first start into the `laoshi-tts-models` volume.
`TTS_PRELOAD=1` (default) warms both language pipelines at startup so the first real reply is
not the slow one.

## Endpoints

- `POST /synthesize` `{text, voice_id, provider}` → `audio/wav` (24 kHz, mono, 16-bit).
- `GET /voices?provider=` → `{voices: [{id, name, provider, language, gender}], providers: [...]}`.
- `GET /health` → per-provider status.

## Q3 benchmark: test each candidate voice on mixed text

```sh
docker compose exec tts python benchmark.py --providers local edge
docker compose exec tts python benchmark.py --providers local --voices zf_xiaoxiao zm_yunxi
```

The script sends a mixed English + Chinese sentence through every requested voice and prints
seconds and output bytes. Pick a voice after listening to a few samples: Kokoro's Chinese
voices and edge's `zh-CN-*` voices differ in how much English they can carry before the
language-switch default takes over.

## Environment

| Variable | Default |
|---|---|
| `KOKORO_MODEL` | `hexgrad/Kokoro-82M` |
| `KOKORO_SPEED` | `0.95` |
| `TTS_PRELOAD` | `1` |
| `HF_HOME` | `/models/huggingface` |

`edge` is an unofficial, free cloud endpoint; its availability and voices can change. Test it
on the homelab before relying on it.
