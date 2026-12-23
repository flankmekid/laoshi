# laoshi (老师)

Laoshi is a personal Mandarin tutor for the phone and desktop. Yue mixes Mandarin into
English conversation and uses more Chinese as your vocabulary grows. You can rename
the tutor and adjust the teaching style, voice and appearance.

![Home, with Yue at her desk and the next activity](docs/screenshots/home.jpg)

| Learn | Lesson | Chat |
| --- | --- | --- |
| ![The HSK 1 lesson path](docs/screenshots/learn.jpg) | ![Ordering a drink in a lesson roleplay](docs/screenshots/lesson.jpg) | ![Chat with three conversation starters](docs/screenshots/chat.jpg) |

| Friendship | Play a scene | Ink |
| --- | --- | --- |
| ![Friendship level and stories](docs/screenshots/friendship.jpg) | ![Scene categories](docs/screenshots/scenes.jpg) | ![Stroke order for the character 月](docs/screenshots/ink.jpg) |

![Yue in four outfits from the shop, each with a different desk item and room](docs/screenshots/looks.jpg)

## Getting around

- **Home** suggests a next activity and links to speaking practice and your HSK estimate.
  Daily and weekly quests, achievement rewards and the shop are there too. Click Yue, her
  desk or the wall to try things on in the room. Coins buy outfits, things for her desk and
  wall, profile frames, inks, papers and seals, and come only from studying.
- **Progress** has your level, skills, monthly history and achievements.
- **Review** starts with due cards. Choose a time budget for a shorter session or follow
  up with guided practice. FSRS schedules the next review from your recall grades.
- **Learn** has a path of ten situations for each HSK band, such as ordering food or
  negotiating rent. New words come two or three at a time, and you can stop at any step.
  There are also poems, short readings, HSK word lists, band tests, a graded reader and
  PDF vocabulary import.
- **Chat** suggests three questions to start from, or you can write your own. Play a scene in
  one of eleven categories, or speak out loud. Search past chats and check what Yue
  remembers. You can approve suggested words for review.
- **Friendship** grows as you talk to Yue and unlocks stories from her life. It never
  goes down. Writing your own personality for the tutor replaces Yue, stories included.
- **Notebook** keeps words, sentences, songs and texts. Saving an entry is separate from
  adding a review card.
- **Ink** opens from the brush icon. Watch a character, trace it, write from memory
  or use a blank grid. It lists the words you struggle with and every word you have met.

For offline study, download materials from Learn while connected. Audio is optional.
The service worker caches the app and public artwork. Private downloads and pending
study events live in IndexedDB by account. Sync before signing out so pending work
reaches the server. AI conversations need a connection.

See the [experience brief](docs/laoshi-experience.md) for product decisions and
[PLAN.md](PLAN.md) for the original architecture.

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

To try the app with no accounts or keys, run `uv run python -m scripts.dev_stack` in `api/`.
It starts a throwaway database, stand-ins for the paid services and the web app on port 5180.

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

Run each group from the repository root.

```sh
(cd api && uv run pytest)
(cd web && npm run check && npm test && npm run build)
```

The [API test harness](api/tests/conftest.py) clears live credentials and uses a
throwaway database. Verify sign-in, device audio and offline sync separately on a
test deployment.

## Implementation notes

- **HSK bands** follow the open 2025 HSK 3.0 list. Levels 1–6 have separate lists.
  The combined 7–9 list uses `hsk_band = 7` and appears as “HSK 7–9” in the app.
- **AI spending** uses a daily target and cap. The API defaults to `DAILY_TARGET_USD=0.05`
  and `DAILY_CAP_USD=0.15`. Optional calls pause at the target. Metered requests reserve
  their estimated maximum cost before sending. See [usage.py](api/app/services/usage.py).
- **Mixed-language speech** uses a voice for each language in a sentence. Compare providers
  with [the TTS benchmark](services/tts/benchmark.py).
- **Word order** uses example sentences from the HSK 3.0 seed dataset
  (CC BY 4.0, attributed in `data/hsk/`). The grader checks for an exact match.
- **Artwork** includes [Yue](web/static/yue/v1/manifest.json) and
  [Moonlight](web/static/yue/v1/moonlight/manifest.json). The install icons are
  drawn from her portrait by [make-icons.py](web/scripts/make-icons.py). Prompts for new
  outfits and shop items are in [cosmetics-art.md](docs/cosmetics-art.md), and
  [cut-art.py](web/scripts/cut-art.py) turns the results into app art.
- **Lessons** live in [lessons.json](api/app/content/lessons.json). Saved progress points to a
  step's `id`, so steps can be added or moved. Never rename or reuse an `id`.
- **Database access** goes through the API. It connects to Postgres with `DATABASE_URL` (the Supabase
  session pooler URI), which has service-role-level access, and scopes every query by the
  verified user id. The service role key is not needed. RLS remains enabled on every table for
  anything that talks to Supabase directly.
- **Embeddings** use `intfloat/multilingual-e5-small` (384 dimensions, `vector(384)`) locally
  with sentence-transformers. If the model cannot load, the API logs the failure and falls back
  to a deterministic hashed embedding so memory retrieval still works.
- **Speech recognition** defaults to local faster-whisper (cloud fallback is a generic
  OpenAI-compatible `/audio/transcriptions` endpoint). TTS defaults to local Kokoro, with
  edge-tts as cloud fallback.
- **Experimental tone scoring** uses faster-whisper word timestamps,
  praat-parselmouth pitch extraction and contour rules. Comparison with MFA alignment and a
  cloud pronunciation API still needs real recordings.
  Tone reports are ephemeral and require local STT. See [docs/TONE.md](docs/TONE.md).

## Data and licences

- HSK 3.0 word data: **hsk3-vocabulary by Yujay (hanzidrill.com/open-data)**, CC BY 4.0.
- CC-CEDICT: CC BY-SA 4.0, maintained by MDBG and its editors.
- Full attribution, transformation notes and licence files are in [data/hsk/README.md](data/hsk/README.md).

## Earlier prototype

The `legacy-v0` tag preserves the FastAPI, Jinja/HTMX and SQLite prototype.
