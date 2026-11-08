# laoshi (老师)

A personal Mandarin tutor. Single user, runs on the homelab, used from any browser.
Talk to it by voice (push-to-talk) and it answers in Mandarin. It also runs FSRS flashcard review.

Production deployment: see [DEPLOY.md](DEPLOY.md).

## Features

- **Chat** (`/chat`): free talk or role-play scenarios (order food, directions, classmate, market,
  taxi, hotel). Each reply shows hanzi, pinyin, English (shown, or on tap) and up to two corrections.
  Type, or hold **按住说话** (or the space bar) to speak.
- **Voice**: SenseVoice-Small speech-to-text and Kokoro-82M Mandarin text-to-speech, both local on the CPU.
  Only the text of a turn goes to the LLM.
- **Review** (`/review`): FSRS flashcards (py-fsrs, FSRS-6). Front: hanzi. Back: pinyin, meaning, audio.
  Keys: space = show answer, 1–4 = Again/Hard/Good/Easy.
- **Words** (`/words`): search by hanzi, pinyin without tones (`nihao`) or English. Filter by HSK level.
- **Import** (`/import`): CSV word lists, or PDF word lists read by a vision model.
- **Word inbox** (`/inbox`): new words from conversations. Accept one to make it a flashcard.
- **Shadowing** (`/shadow`): hear a sentence, repeat it, and see which characters matched.
- **Settings** (`/settings`): HSK level, new cards per day, English default, voice, LLM model,
  monthly LLM cost, and backups.

## Run locally

With Docker (voice included; the first start downloads about 1.3 GB of models):

    docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build

Then open http://localhost:8000. The dev file turns off the Cloudflare Access check.

Without Docker:

    uv sync --extra voice          # leave out --extra voice for a text-only setup
    cp .env.example .env           # for reference; export the variables you need
    export LAOSHI_ACCESS_CHECK=off DEEPSEEK_API_KEY=sk-...
    uv run alembic upgrade head
    uv run uvicorn app.main:app

Voice needs `ffmpeg` on the PATH. Data goes to `./data/` (git-ignored). Tests: `uv run pytest`.

## Configuration

All settings are environment variables. See [.env.example](.env.example). Main ones:

| Variable | Purpose |
|---|---|
| `DEEPSEEK_API_KEY` | LLM key. The default model is `deepseek-flash` in non-thinking mode. |
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL` | Swap to another OpenAI-compatible provider. |
| `CF_ACCESS_TEAM_DOMAIN`, `CF_ACCESS_AUD`, `CF_ACCESS_EMAIL` | Cloudflare Access JWT check. Requests are refused if these are unset. |
| `LAOSHI_ACCESS_CHECK=off` | Turns the check off, for local development only. |
| `LAOSHI_VOICE=off` | Skips loading the speech models. |
| `TZ` | The study day rolls over at 04:00 and backups run at 03:00 in this timezone. |

## CSV format

The header row can use any of these names: `hanzi`/`simplified`/`word`, `pinyin` (optional),
`english`/`meaning`/`definition`, `hsk`/`hsk_level`/`level` (optional).
Commas, tabs and semicolons all work, and so do UTF-8 and GB18030 files.
Without a header, the columns are read as `hanzi,pinyin,english,hsk_level`.
Blank pinyin is filled in by pypinyin, and tone numbers become tone marks.
Duplicates (same hanzi and pinyin) are skipped. Try `samples/hsk1-sample.csv`.

## How it fits together

```
app/
  main.py            app factory, startup (DB, LLM, voice, jobs)
  access.py          Cloudflare Access JWT check (middleware)
  srs.py             FSRS scheduling and the review queue
  llm/               provider interface + OpenAI-compatible client (DeepSeek default)
  tutor/             JSON contract, prompts, scenarios, turn service, shadowing
  speech/            SpeechToText / TextToSpeech interfaces, SenseVoice, Kokoro, ffmpeg
  vocab/             CSV and PDF import, pinyin helpers, word inbox
  maintenance.py     nightly backup, 7-day audio cleanup
  routes/            pages and API endpoints
  templates/, static/  Jinja + HTMX, one small JS file per feature
migrations/          Alembic
```

The LLM prompt is ordered for DeepSeek's prefix cache: fixed rules first, then the session
(level, scenario), then the history, and only the last message carries the due words and the new utterance.

## Known limits

- The speech recogniser can hide mistakes. It often "hears" the right word even when the pronunciation is off,
  so shadowing scores and transcripts are not a pronunciation or tone grade.
- pypinyin does not always produce neutral tones (爸爸 → `bà bà`). Check pinyin that was filled in automatically.
- Conversation text and PDF page images go to DeepSeek (servers in China). Audio and all stored data stay on the homelab.
