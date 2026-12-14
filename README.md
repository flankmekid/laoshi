# laoshi (老师)

A personal Mandarin learning app for one owner. The centre of the app is a customizable tutor
character who talks with you in text and optional voice. The character starts mostly in English
with some Chinese words mixed in, then uses more hanzi as your known vocabulary grows.

It is a learning app, not a chatbot. Every chat turn serves review, practice, or level progress.
The source of truth for the build is [PLAN.md](PLAN.md).

**Status.** Phases 0–4 are implemented in code: auth, schema, seeding, FSRS, the HSK word
browser and tests, the chat/character, memory, avatar, voice services, reader, PDF import and
an experimental local tone path. Their acceptance gates are not yet satisfied: those need the
live Supabase project, the homelab deployment and real use. Q2 (the in-app DeepSeek budget) is
still open, and the plan's MFA-vs-cloud tone spike has not been completed. See
[Not built yet](#not-built-yet).

## What is in the app

- **Home**: the animated laoshi avatar, idle lines that refresh every 20–40 seconds, your HSK
  estimate and progress, and a profile menu.
- **Revise**: plain FSRS-5 review, due cards first, then today's new words.
- **Study**: HSK 3.0 band coverage, a searchable word browser with detail pages, band tests
  (meaning, reading, listening, word order), the graded reader, and PDF word import.
- **Chat**: *Review with laoshi* (flashcards with character reactions, then 3–5 graded practice
  prompts) and *Chat with laoshi* (topic conversations with inline or end-of-session
  corrections). Both build long-term memories and mistake patterns.
- **Customize**: character name, personality presets and free text, teaching-style sliders,
  voice, avatar parts, daily new-word limit, known threshold, and STT/TTS provider.
- **Voice**: push-to-talk STT, Kokoro TTS (local) with an edge-tts cloud option, lip sync, and
  listening items. Mixed English/Chinese text switches voices per language run.
- **Tone check**: after a voice answer in review or chat, each spoken hanzi is scored against its
  expected tone and shown with a small pitch curve (your contour over the target). Experimental
  and local-only.
- **PDF import**: Qwen vision reads a page and returns words to add to your deck.
- **PWA**: installable on the phone; API responses are never cached by the service worker.

## Architecture

```
web/                  SvelteKit (adapter-node), PixiJS avatar, PWA
api/                  FastAPI: auth, FSRS, NLP, tests, LLM orchestration, memory, audio cache
services/stt/         faster-whisper STT (+ optional cloud fallback)
services/tts/         Kokoro + edge-tts behind one TTS interface
supabase/migrations/  schema, RLS, pgvector, triggers
data/hsk/             HSK 3.0 seed and CC-CEDICT, with licences
docker-compose.yml    api, web, stt, tts behind Cloudflare Tunnel
```

The browser signs in with Supabase Auth and gets a JWT. It calls SvelteKit at `/api/*`; the
SvelteKit server proxies those requests to FastAPI with the browser's `Authorization` header.
FastAPI verifies the JWT and reads and writes Postgres with a server-side connection. The
browser only ever holds the Supabase URL, the public anon/publishable key, and the user's
session.

## Run it

The homelab deployment (Supabase project, Cloudflare tunnel, models, benchmark checks) is
documented step by step in [SETUP.md](SETUP.md). The short version:

```sh
cp .env.example .env     # fill in Supabase, DATABASE_URL, DeepSeek, Qwen (optional)
docker compose up -d --build
```

Then open `https://laoshi.apocrypha.ro` (or your `ORIGIN`).

### Local development, without Docker

API (needs a Postgres with pgvector; a Supabase dev project is easiest):

```sh
cp .env.example .env
cd api
uv sync --extra embeddings
uv run uvicorn app.main:app --reload
```

`AUTO_MIGRATE` and `SEED_ON_START` default to `true` outside the Docker images, so the first
start applies `supabase/migrations/*.sql` and seeds the words.

Web, in another terminal:

```sh
cd web
npm install
# put PUBLIC_SUPABASE_URL, PUBLIC_SUPABASE_ANON_KEY, API_INTERNAL_URL=http://localhost:8000
# in web/.env (or export them)
npm run dev
```

The SvelteKit dev server proxies `/api/*` to FastAPI, so the browser still talks to one origin.
For text-only work set `VOICE_ENABLED=false` (the voice services need not be running). Running
`services/stt` and `services/tts` locally requires their own dependencies; see their READMEs.

Windows note: async psycopg cannot use uvicorn's default Proactor event loop on Windows. For
local development there, run the API under WSL or Docker, or start uvicorn with a selector loop
factory (the Linux homelab deployment is unaffected).

## Checks

```sh
cd api && uv run pytest          # FSRS, code-switching, HSK estimate, test grading, auth, LLM
cd web && npm run check          # svelte-check
cd web && npm run build          # adapter-node build
```

The backend suite currently covers the four systems named in PLAN rule 5 (FSRS scheduling,
code-switching validator, HSK estimate, test grading) plus auth verification, prompt ordering,
JSON contracts, tokenization, seed parsing, LLM retry behaviour, and tone-shape/pipeline tests.
Tests are unit-level; the
Phase 0 Supabase sign-in and RLS acceptance checks happen against the live project.

## Decisions made while building

- **Q1 / HSK bands**: the open 2025 HSK 3.0 list has levels 1–6 and one combined 7–9 list (5,600
  words). `hsk_band` is 1–6, and `7` means HSK 7–9; the UI renders that as "HSK 7-9". The list is
  not split into separate 7, 8 and 9 bands because the syllabus does not supply one.
- **Q2 / DeepSeek budget**: not implemented inside the app yet. Use DeepSeek's own prepaid
  balance / hard spend limit as the guard. This remains open.
- **Q3 / mixed-language voice**: the TTS service ships local Kokoro and cloud edge-tts; mixed
  sentences switch voice per language run. The voice choice is left to the owner after running
  `services/tts/benchmark.py`.
- **Q4 / word-order examples**: example sentences come from the HSK 3.0 seed dataset
  (CC BY 4.0, attributed in `data/hsk/`), not from Tatoeba. Grading is exact against a fixed
  sentence, no LLM.
- **Q5 / art template**: the placeholder art uses a 1024×1536 transparent canvas and fixed
  anchors. Real art can replace files with the same names and manifest; confirm this size before
  final art.
- **Database access**: the API connects directly to Postgres with `DATABASE_URL` (the Supabase
  session pooler URI), which has service-role-level access, and scopes every query by the
  verified user id. The service role key is not needed. RLS remains enabled on every table for
  anything that talks to Supabase directly.
- **Embeddings**: `intfloat/multilingual-e5-small` (384 dimensions, `vector(384)`), run locally
  with sentence-transformers. If the model cannot load, the API logs the failure and falls back
  to a deterministic hashed embedding so memory retrieval still works.
- **Voice providers**: STT defaults to local faster-whisper (cloud fallback is a generic
  OpenAI-compatible `/audio/transcriptions` endpoint). TTS defaults to local Kokoro, with
  edge-tts as cloud fallback.
- **Phase 4 tone scoring**: the first local cut uses faster-whisper word timestamps,
  praat-parselmouth pitch extraction and contour rules. It is not the plan's MFA alignment and
  not a cloud pronunciation API; that comparison remains a spike to run with real recordings.
  Tone reports are ephemeral and require local STT. See [docs/TONE.md](docs/TONE.md).

## Data and licences

- HSK 3.0 word data: **hsk3-vocabulary by Yujay (hanzidrill.com/open-data)**, CC BY 4.0.
- CC-CEDICT: CC BY-SA 4.0, maintained by MDBG and its editors.
- Full attribution, transformation notes and licence files are in [data/hsk/README.md](data/hsk/README.md).

## An earlier prototype

The previous laoshi build (FastAPI + Jinja/HTMX + SQLite, Cloudflare Access, FSRS-6, local
SenseVoice voice) is preserved in git at tag `legacy-v0`. The build in the working tree follows
the new plan through phase 4: SvelteKit + Supabase + the character, memory, avatar, voice,
reader, PDF-import and experimental tone-check work.

## Not built yet

- **Tone scoring validation and the MFA-vs-cloud spike.** Section 9 of PLAN.md starts with a
  time-boxed spike comparing local MFA + parselmouth with a cloud pronunciation-assessment API.
  The local path described in [docs/TONE.md](docs/TONE.md) is an interim substitute: it uses
  Whisper word timings, not MFA. It has been checked against synthetic contours and a fake
  microphone, not real learner recordings, and the tone rules are heuristic. The plan's spike
  comparison is still open.
- **Q2, the DeepSeek monthly budget.** There is no in-app token counter or hard limit. The
  DeepSeek console's prepaid balance/spend limit is the guard for now.
- **Live acceptance checks.** Phase 0's phone/laptop sign-in and second-account isolation, the
  seven days of real review use behind the HSK estimate, the voice benchmarks, and a full
  voice review on the phone all happen after the owner deploys. The code has unit and local
  integration checks, but not these live ones.
