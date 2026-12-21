# Visual novel implementation contract

The engine renders reviewed, versioned data. Free writing and voice conversations belong to Yue. Supporting characters use authored choices. Exercise text is graded as a language task and never becomes unrestricted NPC dialogue. Keep the main story playable without an AI provider.

## Input and output moderation comes first

1. Authenticate and verify session ownership. Normalize a classification copy of text, transcribed speech and relevant image captions while preserving the original for legitimate corrections. Apply length limits and inspect multilingual context including pinyin. Avoid keyword substring bans.
2. Distinguish translation, quotation, learner mistakes and disclosures from targeted abuse or sexual advances. Explain quoted vocabulary neutrally when educational. For direct abuse, offer a brief boundary and a useful alternative. For sexual remarks, decline plainly and redirect. Avoid taunting the learner, shaming or reinforcing harassment with elaborate scenes. Never infer misconduct from a low-confidence transcript.
3. For blocked input, return a reviewed local response before generation, memory extraction, search, rewards or TTS. Use a short rate limit for repeated abuse. Keep learning available. For uncertainty offer a neutral rephrase prompt. Record counts and category only in operational logs.
4. Buffer a coherent reply for output checks before streaming approved bubbles. Scan translations, tips and suggested messages too. Never speak or memorize rejected content. If moderation is unavailable, use reviewed fallbacks and retain authored modes. Validate the performance impact against current chat latency.
5. Test quoted profanity vs direct insult, harmless homophones, voice misrecognition, mixed scripts, repeated abuse, unwanted advances, ordinary family topics, personal disclosures and unsafe output spanning two bubbles. Compare behavior in roleplay and chat.

## Content packs

A chapter has a stable ID, version, prerequisite lesson IDs, target words/grammar, story flags, estimated duration, season, start node and node dictionary. Reference immutable catalog IDs for sprites, backgrounds, voice clips and gifts. The following fixture illustrates node semantics. Replace example IDs with seeded keys before loading.

```json
{
  "id": "p01", "version": 1, "start": "window",
  "requires": {"lessons": ["introductions"], "targets": ["你好", "叫", "名字", "认识", "也"], "minimum": 0.6},
  "nodes": {
    "window": {
      "scene": "online.study", "speaker": "yue", "pose": "surprise",
      "zh": "我也在杭州。", "en": "I’m in Hangzhou too.", "voice": "p01.window.1",
      "choices": [
        {"id": "lake", "zh": "西湖远吗？", "en": "Is West Lake far?", "next": "lake"},
        {"id": "food", "zh": "你喜欢吃什么？", "en": "What do you like to eat?", "next": "food"}
      ]
    },
    "lake": {"speaker": "yue", "zh": "不远。", "en": "It’s close.", "next": "end"},
    "food": {"speaker": "yue", "zh": "我喜欢吃面。", "en": "I like noodles.", "next": "end"},
    "end": {"complete": true, "grant": ["photo.study_window"]}
  }
}
```

Record chosen IDs so a01 can call back to lake or food. Provide character-specific Mandarin audio, synchronized English subtitles, optional pinyin, replay, speed, text size, voice mute and history. Reuse tokenization with reviewed pronunciation overrides. Validate every referenced ID, localization and audio license. Reject unreachable nodes, dangling edges, accidental loops, duplicate keys, impossible gates, unavailable assets, privileged client effects and missing platonic endings. Bundle text with the pack and fall back to subtitles for missing audio.

## Unlock evaluation

Require the prior mandatory chapter. For learning eligibility accept either all assigned lessons plus a proposed 60% of distinct targets demonstrated in scored work, or an equivalent short assessment. See [the v2.4 gate table](LAOSHI-V2.4-PLAN.md) for the pilot thresholds. Compute correct independent attempts per target as a boolean credit. Repeat taps, hints and passive exposure cannot fill the denominator. Round required count up. Empty target lists need an explicit ungated designation. Count previously demonstrated equivalents for placement users. Show missing targets with a short practice link. Unlock permanently once earned, even after an SRS lapse. Never grant credit from client-reported percentages. Story choices express preference and do not have a correct answer.

## State and transactions

- Proposed rows keyed by owner include story_run(user_id, chapter_id, version, mode, run_id, node, revision), story_choice(run_id, event_id, origin, choice), story_flag(user_id, key, value), social_event(user_id, character_id, event_id), room_slot(user_id, room, slot, item) and grant_receipt(user_id, source, reward). Use unique constraints on each event and grant identity. Keep published content separate from personal saves.
- Require verified auth and owner filtering for reads, writes, nested choices and media. Restrict direct table access and apply row policies. Test signed-out and foreign-account requests. Do not send future titles or private memory into public caches.
- GET /api/stories returns available locations, anonymous locked markers and in-progress checkpoints. POST /api/stories/{chapter}/start pins a published version. POST /api/story-runs/{run}/advance accepts only event ID, revision and choice or exercise attempt. Lock the run, return the recorded result for duplicate event IDs, reject stale revisions with a resume pointer, verify eligibility, apply authored effects, save cursor and commit grants atomically.
- Persist after each choice and scene. Stop auto-play on backgrounding. Cache eligible content locally per user, queue ordered attempts and defer authoritative grants until sync. Resolve divergence by showing the server checkpoint. Clear local private state on account change. Maintain old packs or map old checkpoints explicitly.
- Replay forks a sandbox of flags and permits ending discovery. Never rewrite canonical relationship status, spend coins, grant duplicates or send memories to Yue. A summer branch affects only its own run until confirmed.
- Filter romantic content server-side by adult eligibility and explicit opt-in. Unknown eligibility defaults to friendship. No player-selected fictional age establishes real eligibility. Do not personalize romantic scenes with private chat logs.

## Persistent casting

Store the cast on the owner's exchange-year save, shared by every chapter. Resolve musician to chen_yutong or chen_yu and volunteer to xu_ning or lin_haoran. Use the four combinations in the story bible. Lin Xia has a fixed ID. Keep romance eligibility, opt-in and relationship status separate from casting.

- Resolve Surprise me once on the server. Save both IDs atomically before a01, including when a learner skips onboarding. Concurrent starts reuse the saved pair. Never infer preferences from chat, gender or study history.
- Lock each identity on first appearance, including messages, photos and map portraits. Changes incompatible with an introduced identity apply to a new playthrough. Turning off romance immediately hides future romantic prompts while preserving friendships, chapter credit and the cast.
- Chapter data references roles. Resolve each role to the saved character ID for localized lines, Chinese written pronouns, English pronouns, sprites, voices, message history, approved callbacks and rewards. Use the actual character ID for relationship history. Never reroll during replay, resume, device sync or the summer branch.
- Test all four rows with romance on and off, both mixed assignments, skipped setup, unknown eligibility and repeated Surprise me requests. Reject missing variant lines or art at pack validation. Check that alternate identities never appear in photos or subtitles and that both friends retain complete platonic endings.

## Availability and QA

First surface unfinished main scenes, then eligible unique encounters, then a short rotating pool. Persist the selection until handled or dismissed. Optional seasonal flavor may rotate, with no permanent reward lost. During long absences advance at most one reversible background detail. Never resolve a choice on the learner’s behalf.

Release fixtures cover all choice edges, locked nodes without spoilers, lesson skips, offline resume, settings changes, duplicate completion, insufficient coins, legacy purchased outfits, absent audio, reduced motion, accessibility navigation, both summer paths and years of inactivity. Run isolated API tests and web checks before enabling a pack.
