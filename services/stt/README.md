# STT service

Push-to-talk speech to text for laoshi.

- Default provider: `faster-whisper`, model `small`, `int8`, language `zh`, CPU.
- Endpoint: `POST /transcribe` (multipart `file`, form `provider`, `language`) → `{"text", "language", ...}`.
  The local provider also returns `words` with start/end timestamps; the API uses those for the
  experimental tone check. The cloud fallback returns no word timings, so tone feedback is
  unavailable there.
- `GET /health` reports the local model state and whether a cloud provider is configured.

## Providers

`local` is selectable in the app's Customize page. `cloud` is an optional OpenAI-compatible
transcription fallback (for example Groq or OpenAI). Configure it with:

| Variable | Meaning |
|---|---|
| `STT_CLOUD_BASE_URL` | OpenAI-compatible base URL, e.g. `https://api.groq.com/openai/v1` |
| `STT_CLOUD_API_KEY` | cloud key |
| `STT_CLOUD_MODEL` | default `whisper-large-v3-turbo` |

The cloud provider is a fallback for the Phase 2 benchmark below; local remains the default.

## Benchmark (PLAN 8.1)

Record a 5 second Mandarin clip on the phone, copy it onto the homelab, and run inside the
container (the model is downloaded into the `laoshi-stt-models` volume on first use):

```sh
# record a 5 second Mandarin clip on the phone, then copy it onto the homelab
docker compose cp /path/to/my-clip.wav stt:/models/sample.wav
docker compose exec stt python benchmark.py /models/sample.wav --models small medium
```

Target: median transcription time under **2 seconds** for a 5 second clip on the homelab CPU.
Pick the smallest model that meets the target. If both miss it, switch the user's STT provider
setting to `cloud` after configuring the cloud variables above.

Model names: `small`, `medium`, or any faster-whisper model id (for example
`Systran/faster-whisper-medium`).
