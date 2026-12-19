# laoshi (老师): build plan

## 1. Summary

laoshi is a Mandarin learning app for one user. The center of the app is a customizable tutor character, also called "laoshi". The character talks with the user in text and optional voice. It starts in English with some Chinese words mixed in. As the user learns words, the character uses more Chinese, until it speaks only Chinese.

laoshi is a learning app, not a chatbot. Every chat feature must serve study: review, practice, or level progress.

Status: phases 0–4 are implemented in code. Phase 4 is an experimental local path (Whisper word
timings + parselmouth), not the MFA-vs-cloud comparison this plan calls for; that spike and
real-recording validation remain open. The acceptance gates have not been met yet: those need
the owner's Supabase/Cloudflare deployment and real use. This file remains the source of truth
for the build.

## 2. Locked decisions

| Area | Decision |
|---|---|
| Users | One user (the owner). Access from anywhere. |
| Frontend | SvelteKit (adapter-node), installable PWA, responsive for phone and laptop |
| Backend | FastAPI (Python). Holds all API keys. Runs LLM, FSRS, NLP, voice. |
| Auth | Supabase Auth, one user account in a new Supabase project |
| Database | Supabase Postgres, Row Level Security on every table, pgvector for memory |
| LLM | DeepSeek API (OpenAI-compatible), called only from FastAPI |
| Spaced repetition | FSRS-5 (use the `fsrs` Python package) |
| Vision ingestion | Qwen vision model, for user PDFs only (phase 3) |
| Avatar | Lin Yue V2 uses individual transparent poses over the Hangzhou study. Keep the layered rig for legacy avatars and voice features. See 7.0. |
| Voice | STT and TTS behind provider interfaces. Try local on the homelab first. Switch to cloud if too slow. |
| Tone scoring | Per-syllable. Phase 4. |
| Hosting | Docker Compose on the Proxmox homelab, exposed with the existing Cloudflare tunnel (suggested: laoshi.apocrypha.ro) |

## 3. Architecture

```
laoshi/
  web/                 SvelteKit app
  api/                 FastAPI app
  services/stt/        STT service (faster-whisper)
  services/tts/        TTS service (provider adapter)
  supabase/migrations/ SQL migrations (schema, RLS, pgvector)
  data/hsk/            seed word lists
  docker-compose.yml
  PLAN.md
```

Request flow:

1. The browser signs in with Supabase Auth and gets a JWT.
2. The browser calls FastAPI with the JWT in the `Authorization` header.
3. FastAPI verifies the JWT with the Supabase JWT secret.
4. FastAPI reads and writes Postgres with the service role key, always scoped to the verified user id.
5. The browser never gets the DeepSeek key, the service role key, or any provider key.

Note: Supabase pauses free-tier projects after a period with no activity. Daily use prevents this. Check the current Supabase policy.

## 4. Data model

All tables have `user_id uuid references auth.users` and an RLS policy `user_id = auth.uid()`, except `words` (shared dictionary).

- `profiles`: display name, avatar image, created date, settings JSON.
- `characters`: name, personality (text), teaching_style (JSON: correction_strictness, pace, switch_speed), voice_id, avatar_parts (JSON part manifest), active (bool).
- `words`: hanzi, traditional, pinyin (tone numbers and tone marks), meanings (JSON), hsk_band, frequency_rank, source.
- `user_words`: word_id, FSRS state (state, stability, difficulty, due, last_review, reps, lapses), known (generated: see section 5.2), added_from (review, chat, reader, pdf).
- `review_logs`: user_word_id, rating, review time, elapsed days, scheduled days, duration_ms.
- `sessions`: kind (review, chat, reader, test), topic, title, start, end, summary,
  last_extracted_message_id.
- `messages`: session_id, role, text, tokens (JSON: segmented words with word_id), audio_url, created.
- `memories`: kind (fact, preference, mistake_pattern, event), content, importance (1 to 5), embedding (vector), last_used.
- `mistakes`: category (tone, measure_word, word_order, vocab, grammar), example, correction, count, last_seen.
- `tests`: hsk_band, kind, created.
- `test_results`: test_id, score, item results (JSON).
- `idle_lines`: hsk_band, character_id, text, tokens JSON, created, used_count.
- `placement_tests`: user_id, adaptive state JSON, current item, result band, created, updated.
- `chat_scenarios`: category, setting, laoshi_role, user_role, goal, key_words, hsk_band,
  source, optional user_id (seed rows are shared).

## 5. Core systems

### 5.1 Vocabulary seed

1. Seed `words` from an open HSK word list in JSON. Check the license before you commit it.
2. Use the HSK 3.0 bands (1 to 9) by default. See open question Q1.
3. Load CC-CEDICT as the dictionary for word lookups outside the HSK list.
4. Do not use the Qwen vision model for the HSK lists. Open data already exists. Qwen is for user PDFs in phase 3.

### 5.2 FSRS and "known" words

1. Use the `fsrs` package for scheduling. Store the full card state in `user_words`.
2. A word is "known" when `stability >= KNOWN_STABILITY_DAYS` (default 21) and the last rating is not "Again".
3. Put `KNOWN_STABILITY_DAYS` in settings.

### 5.3 Code-switching engine

This system decides which words the character says in Chinese. It uses two inputs.

1. Known words: the character always says known words in hanzi.
2. Global ratio: the character also uses some unknown words in hanzi, for exposure. The ratio rises with the estimated level and with the `switch_speed` setting.

Implementation:

1. Before each LLM call, build a word context: the known words most relevant to the topic (max 150), today's target words, and the current global ratio.
2. Put the word context and the rules into the system prompt.
3. After the LLM replies, segment the reply with jieba.
4. Count the hanzi words that are not known and not target words.
5. If the count is above the allowance, regenerate once. If it is still above, keep the reply and mark the extra words as "new" in the UI.
6. Store the segmented tokens with word ids in `messages.tokens`.

Every hanzi word in the UI is tappable. A tap shows pinyin, tone marks, meaning, and an "add to deck" button. Generate pinyin with pypinyin. Get meanings from `words` or CC-CEDICT.

When almost all of the user's level vocabulary is known, the character speaks only Chinese, with English only for new grammar explanations.

### 5.4 Character prompt

Build the system prompt from these parts, in this order:

1. Fixed rules: you are a Mandarin tutor, stay in character, keep replies short, follow the code-switching rules, never use a word outside the allowance.
2. Character: name, personality, teaching style.
3. Word context (section 5.3).
4. Retrieved memories (section 5.5), max 8.
5. Active mistake patterns, max 5.
6. Mode instructions (review or chat, see section 6).

Ask DeepSeek for structured JSON when the app needs to grade or parse a result. Validate the JSON with Pydantic. Retry once on a parse error.

### 5.5 Long-term memory

1. At the end of each session, send the transcript to the LLM. Ask for a JSON list of new memories and mistake patterns.
2. Store each memory with an embedding in `memories`.
3. Update the `mistakes` counts.
4. Before each reply, retrieve the top memories by vector similarity to the current topic, plus the most recent memories.
5. Do not send the full chat history. Send the last 10 messages plus the retrieved memories.

DeepSeek has no embeddings endpoint. Run a small multilingual embedding model on the homelab CPU (for example a small bge or e5 model). Check the vector size before you write the migration.

### 5.6 HSK level estimate

1. For each band, compute coverage = known words in band / words in band.
2. The base level is the highest band with coverage of 80% or more.
3. Test results adjust the level. A passed band test confirms the level. A failed band test caps the level at the band below.
4. Progress % = coverage of the next band.
5. Show "HSK n" and the progress % in the top right corner of the home screen.

### 5.7 In-app tests

Generate tests from the database, not from the LLM, so that grading is exact.

Item types:

1. Meaning: hanzi to English, multiple choice.
2. Reading: hanzi to pinyin with tones, multiple choice.
3. Listening: TTS audio to hanzi, multiple choice (phase 2 and later).
4. Word order: arrange words into a correct sentence. Use example sentences from a fixed source (see open question Q4).

A band test has 20 items. The pass mark is 80%.

### 5.8 Idle lines

1. Generate a pool of short lines for each band and character with one batch LLM call.
2. Each day, refresh part of the pool with lines that use the user's known words and the words due today.
3. The home screen shows a random line from the pool every 20 to 40 seconds, and on app open.
4. Run the code-switching validator on idle lines too.

### 5.9 Translation display

1. Every laoshi chat reply and idle line carries a full English `translation` from the same LLM
   call that produced the Chinese text. Never make a second call for translation.
2. The Translations setting is Auto / Always / Tap to reveal / Off (default Auto).
3. Auto shows the translation up to HSK 2, uses tap-to-reveal at HSK 3 and 4, and turns
   translations off from HSK 5. Use the level estimate from section 5.6.
4. Corrections keep their own English notes.
5. Show the translation below the Chinese, in smaller gray text.

### 5.10 Correction accuracy

1. Correct only clear errors: wrong word, wrong word order, wrong measure word, or missing
   required particle.
2. A grammatical sentence is not corrected, even when another version is slightly more natural.
   The more natural version may be mentioned in the reply as a tip, not as a correction.
3. Never quote the user with words the user did not write. If an exact quote cannot be given,
   leave the quote empty.

### 5.11 Onboarding and placement

1. Onboarding runs once, on the first sign-in. "Run setup again" in Customize restarts it.
2. Steps: theme (live preview), profile (name and preset icon), placement, teaching style,
   laoshi setup, daily goal, finish. Every step except placement has a Skip button.
3. Save after each step; a closed tab resumes at the saved step.
4. Placement starts at HSK 1 and generates meaning and reading items from the database, plus
   listening items when TTS works (section 5.7). Three correct in a row moves up one band; two
   wrong in a band stops. At most 25 items. The result is the highest band passed. A total
   beginner may skip the test and start at HSK 1.
5. Add every word of each passed band to the deck as seen, with a 7-day first stability. FSRS
   corrects the interval if the user forgets a word. New words start at the first band not
   passed. Never overwrite the FSRS state of a word that has a review log.
6. Teaching style asks four short preference questions and maps the answers to a personality
   preset, correction mode, and switch speed. Show the result and let the user change it.
7. The finish screen greets the user by name, in the chosen style, at the placement level.

### 5.12 Persistent chats

1. Leaving the chat screen, switching tabs, or closing the app never ends a chat.
2. The End button asks for confirmation and saves the lesson. Ended chats stay readable,
   show an "Ended" label, and can be reopened with Continue.
3. The chat entry screen lists chat history under the two cards: title, topic, last message
   preview, date, newest first. Chats can be renamed, deleted with confirmation, and opened
   at the bottom with full history.
4. Generate a short English title (max 5 words) after the third message.
5. Reopening sends only the last 10 messages plus retrieved memories, never the full history.

### 5.13 Incremental memory extraction

1. Extract memories when the user ends a chat, or from a background job after 30 minutes with
   no new message.
2. Store `sessions.last_extracted_message_id`. Each run processes only messages after it, so
   a reopened chat never produces duplicate memories.

### 5.14 Scenario roleplay

1. Each topic category has at least 8 scenarios stored in `chat_scenarios`. A scenario has a
   setting, laoshi role, user role, goal, key words, and HSK band.
2. Generate extra scenarios with one batch LLM call per category when the eligible pool is
   low; filter generated scenarios to the user's level.
3. Pick a scenario not used in the last 5 chats of that category, matching the user's level,
   preferring scenarios whose key words are due or new today.
4. Laoshi opens in role, sets the scene in one or two easy sentences, and starts the roleplay.
   Laoshi may step out with "quick tip:" and step back in.
5. Show the scenario in a small chat banner with a "New scenario" button. Custom topics build
   a scenario from the user's text with the same structure.

### 5.15 Read-aloud

1. Every laoshi chat message has a speaker button that reads the main reply only, not the
   translation or corrections.
2. A second tap stops playback; starting another message stops the current one. Loading and
   failure states stay on the button and never block the chat.
3. It works even when the voice chat setting is off; that setting only controls autoplay and
   push-to-talk.
4. Audio is cached by text hash plus voice id. Mixed English/Chinese text is split by
   language, synthesized, and joined in order when needed.

## 6. UI

### 6.1 Home screen

- Center: the laoshi avatar, large. A speech bubble shows idle lines.
- Top left: user profile picture with a dropdown (profile, account, sign out).
- Top right: "HSK n" and the progress %.
- Bottom tab bar, left to right: Revise, Study, Home (center), Chat, Customize/Settings.
- A tap on the avatar or on Chat opens the chat entry screen.

### 6.2 Chat entry

The chat entry screen shows two choices:

1. Review with laoshi: a daily study session (section 6.3).
2. Chat with laoshi: a topic chat (section 6.4).

### 6.3 Review

1. The Revise tab is the review flow: show the FSRS due cards, then up to N new words (default 10, in settings).
2. The "Review with laoshi" card on the chat entry screen opens `/revise`. The old `/chat/review` URL redirects there so old links keep working.

### 6.4 Chat with laoshi

1. The user picks a topic: daily vocabulary, technology, food, travel, school, or a custom topic.
2. A scenario banner shows the roleplay setting; the player can request a new scenario.
3. The correction strictness setting controls corrections: inline after each message, or a summary at the end.
4. Chats stay open until the user ends them; ended chats show their transcript, an "Ended"
   label, a Continue button, and a "What you learned" summary.
5. Chat history appears on the chat entry screen with rename and delete controls.

### 6.5 Revise and Study tabs

- Revise: plain FSRS review, without the character. This is the fast mode.
- Study: browse words by HSK band, word detail pages, start a band test. The graded reader goes here in phase 3.

### 6.6 Customize/Settings

- Character: name, personality (presets plus free text), teaching style sliders, voice picker, avatar parts.
- App: new words per day, known threshold, voice on or off, STT and TTS provider, translations,
  learning steps.
- Setup: "Run setup again" restarts onboarding.

## 7. Avatar rig

### 7.0 V2 Home artwork and implementation handoff

Use [the pose preview](docs/yue-poses.jpg), [asset manifest](web/static/yue/v1/manifest.json) and [approved art direction](docs/laoshi-experience.md#lin-yue-visual-direction) for the V2 Home rollout. This takes precedence over the placeholder artwork instructions below for Yue. The existing app still needs integration.

1. Use 林月 (Lín Yuè) with jade eyes, bronze glasses, hair up, jade pin and ink-navy calligraphy outfit. Preserve user-selected names and custom characters. Default to the book pose. Moonlight is an optional unlock with [12 matching poses](docs/yue-moonlight.jpg), its own [animated proof](docs/yue-moonlight-blink.png) and [72 combinations](docs/yue-moonlight-face-check.png). Resolve outfits.moonlight from the root manifest. Resolve poses and faceAtlas from the selected outfit manifest. Keep backgrounds on the root manifest. Swap the pose and its matching atlas together.
2. Load /yue/v1/manifest.json and resolve its filenames relative to that URL. Use a separate static-poses renderer with the optional face atlas below. Do not pass this manifest to the legacy layer loader. Keep the legacy rig available on failure and for custom avatars.
3. Use the muted overcast study, portrait for tall screens and landscape for wide screens. Fit the backdrop with cover. Draw the pose with preserved aspect ratio, bottom center anchored above navigation, leaving the face and hair clear of the dialogue bubble. Keep the room and teacher independent. Do not flip the sprites.
4. Start with one background and one pose. Load the next pose on demand, wait for decode, briefly crossfade and release the old texture. Switch instantly for reduced motion. Do not preload all poses or include the preview in the runtime bundle.
5. Follow the six expression mappings in the manifest. Use welcome on return, book for the Home introduction, read during quiet study and explain when teaching. Reserve tease and wry for familiar banter. Never react to a learner error with mockery.
6. Check a narrow phone, tablet and desktop for crop, loading failures, navigation overlap, alpha edges and stable alignment. Check rapid pose changes, stale loads and texture release. Glasses are baked into the default poses and overlays. Moonlight is glasses-free.

#### Facial animation assets

See [all 72 combinations](docs/yue-face-check.png) and the [day and rainy night preview](docs/yue-study.png). Each preview column is a separate phone-sized composition. Use backgrounds by default. See [all five rooms](docs/yue-environments.jpg) for backgroundVariants.morning, sunset, rainNight and winter. Only fetch the active orientation. The reading pose has 75 px high eye patches to keep the overlay rectangles separate. Read each frame's own dimensions. Verify alignment again in the live renderer.

- See [animated proof](docs/yue-blink.png) and [frame coordinates](web/static/yue/v1/face.json). Resolve manifest.faceAtlas relative to the pose manifest, then image relative to that JSON. Share one 544 × 672 RGBA texture. Keep the preview out of runtime.
- The eight supported poses are book, welcome, listen, explain, proud, concern, tease and read. Leave think, laugh, surprise and wry static. Clear old overlays immediately on pose changes. If loading fails, keep the original sprite.
- Draw in the base 768 × 1024 canvas, before scaling or anchoring. Each part's at is its top-left destination [x,y]. Each frame is [sourceX,sourceY,width,height]. Draw at native size with source-over alpha. Replace each layer from the unchanged base on each update. Never accumulate overlays. Use no mipmaps for this atlas and prevent texture bleeding.
- Open eyes use the base. Blink every 2–6 seconds, independent of speech. Show half for 50 ms, closed for 80 ms, half for 50 ms, then remove the eye patch. Pause timers on hidden tabs.
- Always draw mouth.rest during silence, including for open-mouth base poses. Use smoothed playback level with a noise gate and hysteresis to select rest, parted or open at 8–12 updates per second. Reset on pause, stop, error and completion. These are speech apertures, not phoneme-specific visemes. Reduced motion keeps open eyes and rest. Test all nine combinations per pose including simultaneous blink and speech.

### Legacy layer rig

The goal is a 2D character that looks alive with few layers. It is not Live2D.

### 7.1 Layers (back to front)

1. hair_back
2. body (clothes)
3. neck
4. face_base
5. eyes: open, half, closed
6. brows: neutral, raised, down
7. mouth: closed, A, I/E, O/U, smile
8. hair_front
9. accessories (optional)

### 7.2 Part template

1. All parts use one canvas size (default 1024 x 1536 px, transparent PNG).
2. All parts align to fixed anchor points: head center, neck base, eye line, mouth center.
3. A JSON manifest lists each part, its file, its anchor, and its group.
4. Expressions are presets: a combination of eyes, brows, and mouth. Presets: neutral, happy, thinking, surprised, proud, gentle_disappointed.

The owner produces the final art outside the app (image generation plus manual layer cleanup). The builder must make simple placeholder art that follows the same template, so that real art can drop in without code changes.

### 7.3 Animation

Render with PixiJS in a canvas.

1. Breathing: scale the body and head groups on Y by 1% to 1.5% with a slow sine wave.
2. Idle sway: rotate the head group by a small angle with a slow, offset sine wave.
3. Blink: switch eyes open, half, closed, half, open at random intervals of 2 to 6 seconds.
4. Hair lag: move hair_front and hair_back with a damped spring that follows the head motion.
5. Lip sync: read TTS audio amplitude with a Web Audio AnalyserNode. Map the amplitude to the mouth frames.
6. Expressions: the backend returns an expression name with each character reply. Cross-fade to that preset.

## 8. Voice

### 8.1 STT

1. Use push-to-talk, not an open microphone.
2. Default provider: faster-whisper on the homelab CPU, int8, language "zh".
3. Benchmark the small and medium models on the homelab CPU. Target: under 2 seconds for a 5 second clip.
4. If the target fails, use a cloud STT provider through the same interface.

### 8.2 TTS

1. Put every provider behind one interface: `synthesize(text, voice_id) -> audio`.
2. The text mixes English and Chinese. Test each candidate voice on mixed sentences before you pick it. Many Chinese voices read English badly, and many English voices cannot read hanzi.
3. Try a local voice first. If quality or speed is not acceptable, use a cloud neural TTS.
4. Cache audio for idle lines and word pronunciations by text hash.

## 9. Tone scoring (phase 4)

Start this phase with a time-boxed spike. Compare two options and pick one.

Option A (local):

1. Align the recording to the expected syllables with Montreal Forced Aligner (Mandarin model).
2. Extract pitch (F0) with parselmouth.
3. Convert pitch to semitones relative to the speaker's mean.
4. Classify the contour of each syllable as tone 1 to 4 or neutral, with rules or a small classifier.
5. Compare with the expected tone. Return a score per syllable.

Option B (cloud): a pronunciation assessment API that supports zh-CN. Check whether it returns tone-level results per syllable before you choose it.

UI: show each syllable in color (correct or wrong), and draw the user pitch curve over a reference curve.

## 10. Phases

Do one phase at a time. Do not start a phase before the previous phase meets all its acceptance criteria.

### Phase 0: foundation

1. Create the repo structure from section 3.
2. Create the Supabase project, the schema, and the RLS policies.
3. Seed the HSK words and CC-CEDICT.
4. Make the SvelteKit login with Supabase Auth.
5. Make FastAPI verify the JWT.
6. Deploy with Docker Compose behind the Cloudflare tunnel.

Acceptance: the owner signs in from a phone and from a laptop. A second account cannot read any user data.

### Phase 1a: learning core

1. FSRS review in the Revise tab.
2. New words per day.
3. Study tab: word browser and band tests.
4. HSK estimate in the top bar.

Acceptance: 7 days of real use with correct due dates. The HSK estimate changes after reviews and tests.

### Phase 1b: the character (text)

1. Character settings: name, personality, teaching style.
2. Code-switching engine and the tappable word popup.
3. Review with laoshi and chat with laoshi, text only.
4. Long-term memory and mistake tracking.
5. Idle lines.
6. Avatar rig with placeholder art: breathing, sway, blink, hair lag, expressions.

Acceptance: a new account sees mostly English. After the owner learns 50 words, those words appear in hanzi in chat. The character mentions a fact from a session at least 3 days old.

### Phase 2: voice

1. STT and TTS services with the benchmark from section 8.
2. Voice picker in Customize.
3. Lip sync.
4. Listening items in tests.

Acceptance: a full review with laoshi session works by voice on the phone. The reply audio starts less than 4 seconds after the user stops talking.

### Phase 3: reading

1. Graded reader: short texts at the user's level, generated with the code-switching rules, every word tappable.
2. PDF ingestion with the Qwen vision model: extract words from a textbook page and add them to the deck.

### Phase 4: tones

1. Tone scoring spike (section 9).
2. Per-syllable feedback in review and chat.

### Parallel art track (owner)

Use the supplied V2 Home art and rollout in section 7.0. Future layered assets can follow section 7.2 independently.

## 11. Out of scope

- More than one user, sign-up pages, or payments.
- Live2D or 3D avatars.
- Open-microphone voice.
- A native mobile app. The PWA covers the phone.
- Free chat with no learning purpose.

## 12. Open questions

- Q1: HSK 3.0 (9 bands) or HSK 2.0 (6 bands)? Default: HSK 3.0.
- Q2: The DeepSeek monthly budget cap. Add a token counter and a hard limit in settings.
- Q3: Which local TTS voice handles mixed English and Chinese well enough? Decide after the phase 2 benchmark.
- Q4: The source of example sentences for word-order test items (for example Tatoeba). Check the license.
- Q5: The owner's art template size. Confirm before the owner makes final art.

## 13. Rules for the builder agent

1. Read this file before each task.
2. Work on one phase at a time. Do not add features that this file does not list.
3. Keep all secrets in `.env` files. Never commit them. Never send them to the browser.
4. Write a migration for every schema change. Do not edit the database by hand.
5. Write tests for FSRS scheduling, the code-switching validator, the HSK estimate, and test grading.
6. If this file is unclear or wrong, stop and ask the owner. Do not guess.
7. Update the status line in section 1 when a phase is complete.
