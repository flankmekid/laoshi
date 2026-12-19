# Laoshi V2 — teaching, chat and handwriting

Build a mobile-first Mandarin tutor for a daily 15–30 minute study session and spontaneous conversation. In six months the learner wants to read and write some Chinese, explore poetry and literature, and hold a basic conversation with a native speaker. Travel and living in China come first, then media and conversation, cultural interest, literacy and exams.

## In scope

### Learning and review

- Prioritize a connected learning algorithm and the teacher's conversational ability. Keep the Anki-style review rhythm. Combine structured HSK vocabulary and grammar with personal interests. Use simplified Mandarin by default and allow Traditional forms and Cantonese comparisons on demand.
- Track meaning, pronunciation, prompted production and conversational use separately. Use repeated lookups, help requests and successful replies to adapt practice. Suggest or gradually introduce relevant vocabulary from chats. Offer Laoshi's guided practice after ordinary review.
- Support a learning path, personal notebook, song study, poetry, graded reading, sentence breakdowns and reversible UI immersion. Include substantial game progression. Put detailed statistics after focused activities.
- Make handwriting a core activity. Demonstrate stroke order, explain components and support practice on touchscreens and desktop. The Ben Lau Ink screenshot is a reference for the brush, paper, grid, trace and free writing controls.

### Laoshi and chat

- Give the customizable tutor a coherent fictional past, tastes, opinions, humour and evolving familiarity. She can disagree and tease. Use natural casual English. Allow extended English and relevant tangents. Use short contextual teaching moments when engagement supports them.
- Use separate conversations with shared per-user memory. Let the learner write immediately, browse history or enter roleplay. Show occasional teacher-initiated unread messages inside the app on opening Chat. Keep the full avatar on Home and in dedicated voice experiences.
- Stream one or several bubbles as one turn. Block sending and stopping until the turn finishes. Recover from network failures. Keep DeepSeek Flash. Support web lookup, especially for specific recordings and lyrics. Treat retrieved text as reference material with no authority over app actions, memory policy or tutor rules.
- Prefer whole Mandarin phrases. Support pinyin above all or unfamiliar words and on tap, adaptive tap-to-reveal translations and occasional natural mixed language. Keep clear errors separate from optional suggestions about natural phrasing. Do not correct casual English.
- Remember interests, prior discussions, learning preferences and difficulties. Require explicit permission before retaining sensitive personal details such as city or university as long-term memories. Provide privacy controls. On chat deletion ask whether to forget its content too.

### Interface and operations

- Preserve warm paper, cinnabar, jade and bookish typography. Combine today's next action with an illustrated room and a richer expressive avatar. Keep contextual navigation out of focused tasks. Prioritize phones, with desktop support for longer work.
- Preserve existing records through migrations. Design for future users while the service remains personal. Aim for at most 5 cents per user per day against today's reported 2–3 cents. Reduce dependence on homelab inference and keep occasional speech practice.

## Deferred

- Hands-free real-time conversation and wider hosting depend on infrastructure.

## What the code does today

- Custom topics become scenarios. The first turn asks the model to open the scene. The learner's original input is treated as a topic. Later turns use nine prior messages plus relevant memories and mistakes.
- The unknown-word allowance counts all English and Chinese words in the denominator and exempts targets. At 90% coverage of the current band from level 1, the prompt can switch to Chinese with a 100% allowance. Auto translation still displays full English through level 2.
- Tokenization already supplies pinyin. The UI can reuse it, with checks for context-sensitive readings. Guided review endpoints already exist. The Chat link opens regular Revise without establishing a guided session.
- Summary quote checks accept both speakers. Memory extraction truncates to the last 14,000 characters while advancing past the whole batch. Chat deletion lacks a reliable link to extracted memories.
- Study pagination can append old results after a filter change. Review writes lack a card version check and duplicate submission key. The frontend test suite focuses on helpers.


Baseline from this review: 47 frontend tests passed and Svelte reported no diagnostics. 118 backend tests passed offline. Three live model tests failed in the configured run and one database test skipped. Live teaching quality and authenticated device flows remain unverified.

## Product decisions

### 1. Adaptive learning

- Finish due reviews by default. Busy-day mode limits the session to a chosen duration, prioritizes overdue items and shows what remains. Never mark postponed cards complete. Offer an optional diagnostic after a long break, with a warm welcome and no penalties.
- Maintain recognition, meaning, listening, pronunciation, prompted production, contextual use and handwriting evidence. Assign priorities by usefulness and learner preferences. Introduce skill schedules only where needed. A learner can prioritize recognition for poetry and speaking for transit.
- Keep independent daily limits for curriculum and chat words. Automatically select repeatedly encountered, relevant words within the chat limit and show a daily list to approve, skip or undo. Start with a proposed three chat words per study day. Deduplicate across sources. Manual notebook saves never force a scheduled review.
- Let unaided production in chat lower practice priority within a session. Never invent an FSRS rating from chat. Keep evidence of hints, lookups and repeated exposures separate. Give the learner one queue, spacing related exercises to avoid giving away answers.

### 2. One teacher and separate conversations

- One customizable teacher in her mid-twenties. Default 林月 (Lín Yuè), addressed as 林老师 or Yue. Support renaming. Start with friendly, adult peer rapport and configurable boundaries. Use occasional teasing, rare slang or emojis, continuity and unlockable scenes, outfits and optional short storylines. Give her stable tastes and a background. Leave autonomous offscreen life simulation out of the initial build.
- Open Chat with immediate input, history, image attachment and optional roleplay. Every few days at most, when relevant, a Home bubble opens one new unread conversation. Use the same ID in Chat to avoid duplication. Respect dismissal, inactivity and memory permissions. No push notification required.
- Beginner replies show Mandarin, pinyin beneath it and a button to reveal English. Offer other annotation modes in reading settings. Allow one-tap word help and grammar breakdowns. Attach a small expandable correction to the learner's message and explain important misunderstandings naturally. Keep optional phrasing tips visually separate.
- Automatically check external facts when useful. Minimize queries, exclude private memories, cite sources and acknowledge missing evidence. Support images of signs, menus, lyrics and homework. Distinguish seeing written lyrics from knowing how a recording sounds. Use explicit consent for persistent sensitive facts, including those in images.
- Allow drafting while a reply streams. Disable sending and manual stop through the final bubble. A timeout or disconnect must release the lock, preserve the draft and support recovery without duplicate turns.

### 3. Ink

- A dedicated Ink destination with Watch, Trace, Recall and Free write. Support finger, mouse, pen tablet and Apple Pencil. Include brush weight, wetness, smoothing, plain paper, grids, scrolls, undo, clear and an optional personal gallery with dated comparisons and export.
- Evaluate legibility separately from stroke order. Show the learner their original strokes and a reference replay. Avoid rejecting an identifiable character solely for a stroke-order variation. An ordered tracing quiz alone cannot guarantee freehand recognition. Prototype reordered examples early, surface uncertainty and allow self-rating when confidence is low. Never grade art mode or count tracing as unaided writing.

### 4. Learning path

- Recommended sequence with skipping. Start with introductions, ordering food and navigating signs, maps and trains. Use reviewed objectives, grammar and examples as a base. Generate personalized variations within each lesson and keep offline fallbacks.
- Mix flashcards, sentence ordering, cloze exercises, roleplay, writing and reading comprehension. After basic HSK 1 introduce occasional literary translation and poetry with modern paraphrase. Keep literary vocabulary distinct from spoken Mandarin.

### 5. Navigation, rewards and wider rollout

- Preserve Review, Learn, Home, Chat and Notebook in the phone dock. Give Ink its own route, persistent one-tap pen shortcut in the main screen header and a direct desktop navigation item. Hide navigation during focused activities. Move Customize to the profile menu. Add Write this character to dictionary entries.
- Start with the approved overcast Hangzhou study. Apply its restrained painted style to other rooms and weather variants. Build backgrounds, avatar layers, foreground and live UI separately. Keep the existing avatar available during the first four milestones.
- Add streaks, XP, levels, daily and weekly quests, achievements, skills, monthly reports, unlockable scenes, currency and cosmetic purchases with earned currency. No lost rewards or relationship decay after absence. Optional friend challenges depend on multi-user support.
- Offline mode includes downloaded lessons and readings, saved dictionary entries, Ink and reviews. Store a per-account outbox with stable event IDs. On reconnect reconcile against the current card version. Prevent duplicate ratings across devices. Clear private cached data on logout. Disable unavailable AI actions with a short explanation. Do not silently use a different model.
- Target a daily average of $0.05 per active user with a hard $0.15 per-user daily ceiling even during long sessions. Proposed accounting includes all metered AI, search, vision and speech costs, measured in USD. Reserve a bounded worst-case amount per request before dispatch, reconcile usage and block over-budget operations. Keep non-AI learning available. Verify actual service costs before enabling each integration.

## Design for review

### Follow one word through the app

1. A learner sends a message about Moon Tang. Save that first message as a learner turn. A free conversation needs no role assignment. Check the specific version before attributing lyrics. Give a personal take grounded in the words available. Avoid stock praise, recycled openings and forced practice questions.
2. The learner taps 月亮. Show Mandarin audio and pinyin. Preserve the song context in a notebook entry if requested. A tap suggests uncertainty. A later successful unaided recall provides stronger evidence.
3. Put relevant words in a suggested queue. Use the existing FSRS scheduler for explicit recalls by skill. Preserve old cards as recognition history. Start other skills on first meaningful attempt. Store the source, skill, assistance and result of each attempt. Keep handwriting at character level so 月 is shared across words.
4. Allocate practice within a time budget. Use short checks to confirm uncertain skills. Seeing a translation or tracing an outline cannot establish independent mastery. A different future lesson can use the moon in a poem, with modern Mandarin paraphrase and optional literary notes.

### Engineering sequence

1. Fix speaker attribution, chunk memory extraction, persist rolling summaries, link derived facts to source messages and guard stale pages and repeated submissions. Explain legacy memory limits. Verify isolation between users.
2. Add skill events, migration and scheduling tests. Keep one review queue with a time budget. Add suggested words and a meaningful recap followed by optional guided practice.
3. Separate conversation and roleplay. The current LLM client uses stream=False and can regenerate a complete response. Buffer and validate complete phrases before showing them. Keep stable turn IDs, recover interruptions and never retract displayed words on regeneration. Account for search, model retries, speech and background tasks before spending.
4. Build Ink and validate reordered handwriting separately from guided tracing. Then deliver one connected mobile lesson with chat, handwriting and recap. Extend to the three initial chapters. Start offline event storage with scheduling and verify offline flows before release.
5. Expand the notebook, media tools, rooms, rewards and character artwork after validating the first learning loop. Gate social and hands-free features on infrastructure.

### Checks

- Test on a phone with an open keyboard and touch canvas and on desktop with mouse and keyboard. Replay a song question, uncertain attribution, a correct sentence, a measure-word error, a tangent, a delayed response and a long conversation.
- Test stroke variants and unsupported characters. Keep brush effects independent of grading. Validate review volume, delayed recall by skill, time to first readable response and daily cost. Verify a forgotten memory stays absent after background processing.
- References: [writing guide](https://github.com/conorbronsdon/avoid-ai-writing), [Hanzi Writer](https://hanziwriter.org/docs.html), [Make Me a Hanzi](https://github.com/skishore/makemeahanzi). Check dataset coverage and redistribution terms before shipping.

## Lin Yue visual direction

The final three-pose sheet and the LEFT panel of the study comparison supersede the earlier wardrobe and lighting studies.

- **Default 林月 (Lín Yuè).** Use the book-holding teacher as the anchor. High near-black bun with a jade hair stick, angular bangs, muted jade eyes, thin bronze glasses, beauty mark under her left eye and jade pendant. Ink-navy wrap cardigan with sleeves secured at the elbows, ivory undershirt and long cream pleated skirt. Glasses are part of this outfit.
- **Moonlight.** Optional unlockable look from the rightmost pose. Loose shoulder-length hair with a crescent clip, ivory sweater, navy skirt and no glasses. Retain the eyes, beauty mark and pendant.
- **Drawing and acting.** Use thin tapered outlines, simple hair masses, broad flat colours and selective cel shadows. Change head rotation, gaze, shoulders and weight between poses. Let playfulness become more frequent with familiarity. Use separate sprites with subtle breathing, blinking and speech movement, plus occasional illustrated scenes.
- **Background.** Follow the restrained Tsukihime Remake-inspired study. Overcast daylight, muted trees and tiled rooftops through the window, wooden desk, blue mug, open workbook and low bookshelf. Preserve clear separation between sprite and setting. Avoid the right panel's dramatic dappled light, glowing edges and glossy reflections, including in afternoon variants.
- **Default asset pack.** [Preview the 12 poses](yue-poses.jpg) and [eight animated faces](yue-blink.png). [V2 Home integration](../PLAN.md#70-v2-home-artwork-and-implementation-handoff) uses [the separate pose manifest](../web/static/yue/v1/manifest.json). Portrait and landscape studies ship separately. Eight sprites have independent blink and speech overlays ready for integration. Think, laugh, surprise and wry use static artwork. [Moonlight](yue-moonlight.jpg) has its own [animated faces](yue-moonlight-blink.png) and the same pose IDs. [All five study variants](yue-environments.jpg) are available to both outfits. See [the implementation handoff](LAOSHI-V2-HANDOFF.md).
