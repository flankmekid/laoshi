# Laoshi v2.4 · A Place of Your Own

Work on main. This release plan takes precedence over earlier proposals for v2.4. The [production checklist](LAOSHI-V2.4-ASSETS.md) is the art handoff. The [masterplan](LAOSHI-MASTERPLAN.md), [story bible](STORY-BIBLE.md) and [engine contract](VN-ENGINE.md) cover the larger exchange year. Tasks below describe planned work.

## What a learner experiences

A new learner meets Yue online, completes an introductory lesson and opens A New Contact. The Hangzhou acceptance leads to a second learning goal. The Wrong Gate turns directions into an actual meeting with the exchange volunteer. Finding the studio grants a key, five starter furnishings and the option to make it Home. Opening the desk resumes learning. Nobody has to play a chapter to keep studying.

For returning learners, use existing lesson completions and independent answers before suggesting practice. Offer the profile once at story entry. Do not replay onboarding, clear friendships or reset currency. Keep the original Home available before arrival and after it.

## Locked decisions

- Mobile navigation becomes Review, Learn, Home, Chat, Stories. Keep Notebook one tap from the header, accessible from Learn and both bookshelves, and preserve /notebook deep links. Keep desktop Ink. The Stories page starts with a small illustrated Hangzhou map, a two-node path and a teaser marker. Use a sliding path panel on mobile and a sidebar on desktop. Hide locked titles, portraits and rewards. The citywide map comes later.
- Home defaults to the illustrated study. After arrival allow per-account selection of Study or Apartment. Remember it on other devices. Stories is independently reachable. Keep Yue's original expressions, existing shop previews, teacher threads and quick review. Offer the low-angle study as an optional visit after arrival. Room assets load on demand.
- Use fixed compatible sockets. Several props can move between authored positions. No drag anywhere. Give touch users a preview, place, cancel, remove and reset flow. An unequipped item stays owned. The starting studio can gain small coin-funded improvements. Reserve room IDs for later chapter-granted larger apartments. Never charge for the larger story unlock.
- Tapping an object uses it. Inspect shows hanzi, pinyin, meaning, a spoken example and add-to-notebook. Record an encounter once per distinct word. Exclude encounters from scored recall, mastery, placement, chapter thresholds and automatic review scheduling.
- Persistent plant care stays light. Proposed behavior is three growth stages with at most one credited watering per study day. After a week away a mature plant can droop slightly. A single tap restores it. No death, currency cost, lost growth, timers to chase or attendance pressure. Use the same gesture for recovery and watering.
- Animate light transitions, steam, a small leaf movement and subtle ambient dust. Battery saver and reduced motion skip continuous movement. Pause when hidden. Preserve meaning and every action in static mode.
- Chapters support portrait and landscape, captions, optional pinyin, Mandarin voice playback, history, replay and checkpoint recovery. Rotation never resets a line, replays a grant or interrupts a choice.

## Profile, voice and privacy

Offer optional preferred name, Chinese name or editable suggestion, pronouns, country, study motivation, exchange background and cast preference. Every field can be skipped. Let Yue ask follow-ups naturally with memory consent. Confirm before saving inferred preferences. Persist only approved facts, provide edit/delete, keep personal values out of asset names, analytics, generated images and public audio. Provide authored neutral lines for missing answers. A preferred name can be shown in text with a generic recorded greeting.

Remove Yue's personality presets, freeform identity and familiarity override from onboarding and customization. Retain correction strictness, pace, explanation detail, immersion, cosmetics and memory controls. Preserve legacy custom histories separately. Use the existing six friendship thresholds. Never improvise a death for Grandma. Keep Yue platonic and the only teacher. Moderate free text, speech, image context and model replies before playback, memory or display. See the engine contract for educational exceptions and fallbacks.

Assign the two friend roles once per year save. Support both female, both male, both mixed assignments, surprise and friendship only. Only Xu Ning or Lin Haoran appears at the gate. No dates in this release. Cast is independent of adult eligibility. Preserve the chosen identities in branches, contacts, recordings and replays.

## Unlock proposal to playtest

Use required lessons plus 60% of a small set of demonstrated targets, down from the earlier 80% proposal. This is a starting tuning value. Prior chapter completion still applies. Never wait for SRS mastery. Round up. Use confirmed equivalent evidence or a short optional challenge to replace lesson completion and word checks. Never grant unearned SRS reviews. Make failed challenges repeatable and show exact missing targets.

| Chapter | Required lesson ID | Five scored targets, three sufficient | Challenge |
|---|---|---|---|
| p01 · A New Contact | introductions | 你好, 叫, 名字, 认识, 也 | Greet and introduce yourself, then recognize a second speaker |
| a01 · The Wrong Gate | city-navigation, plus p01 | 地铁, 站, 出口, 左边, 右边 | Understand a station exit and follow directions to the gate |

These IDs and target words exist in api/app/content/lessons.json. Introduce 杭州, gate numbers and exchange terms with inline support. Do not silently add those to prerequisites. Propose five short checks per challenge with at least three correct, including the core task of introduction or navigation. Verify attempts server-side. The challenge bypasses lessons only for story access. It never skips a mandatory chapter. Keep chapter unlocks permanent.

## Build order on main

1. **Baseline and contracts.** Record v2.3 accounts, saves, ownership, art paths, startup and device behavior. Define flags for Stories, apartment and tutorial. Use additive migrations after the current latest migration. Make production code tolerate absent packs. Integrate changes in small testable commits without mixing unrelated chat fixes.
2. **Asset production and runtime contract.** Follow the checklist. Keep source Blender files off the server. Export immutable WebP assets and public manifests. Test two slots and both lighting modes before the full batch. Keep the previous renderer available.
3. **Interactive viewer.** Add a lazy PixiJS room component beside Scene.svelte. Use explicit layer order and normalized visible hit polygons. Do not treat the floor anchor as a hit target. Provide DOM equivalents, keyboard focus, 44 px hit areas, bounded zoom and a reachable action sheet. Unload textures on route change. Keep Home usable while art loads.
4. **Room inventory and inspection.** Extend rewards.py and the cosmetics API with separate room IDs and a catalog of compatible positions. Use unique grants, transactional coin deductions, server-validated ownership, placement revision checks and account-scoped offline state. Preserve existing desk, wall and outfit purchases. Allow offline browsing, defer paid changes until connected. Watering and encounters must tolerate delayed duplicate sync.
5. **Conversation and profile.** Apply moderation before enabling proactive messages. Replace conflicting prompts, migrate preferences safely, implement optional profile and cast selection. Keep the account export and deletion paths complete.
6. **Story engine.** Build a versioned pack validator, eligibility service, canonical saves, isolated replay and deterministic choice handling as specified in VN-ENGINE.md. Integrate with Learn and Stories using one server-provided state. No model call is required to play a chapter.
7. **Navigation and chapter content.** Switch the mobile tab only when Stories is usable. Produce p01 and a01, 15–20 minutes each. Persist the first question, volunteer identity, gate photo and key. On canonical arrival grant the studio once. Use full cast tests before enabling both chapters.
8. **Release.** Run backend tests against disposable Postgres, npm.cmd run check, npm.cmd test and npm.cmd run build in web. Verify the release build and cache upgrade on desktop and iPhone. Confirm day/night, both orientations, keyboard, reduced motion, airplane mode, account switches and forced interruption. Roll back flags without deleting saved data.

## Definition of done

- [ ] A new learner can reach their apartment through normal practice. A returning learner can use the challenge. A study-only learner can ignore Stories.
- [ ] Choosing a default location survives sign-out and device changes. Notebook stays accessible with neither room unlocked.
- [ ] Two users cannot see or change each other's rooms, saves, profiles or invitations. Offline replay cannot duplicate coins or starter grants.
- [ ] All four cast pairs work. Both volunteer versions have the same objectives, timing and rewards. Friendship-only paths never show dating prompts.
- [ ] The player can move an item, inspect a word, recover a drooping plant, buy a renovation and keep it through an update.
- [ ] All required rows in the art checklist have evidence. Missing audio or a failed layer leaves a usable alternative. The public cache never stores personalized data.
- [ ] Keep subsequent autumn chapters, spring romance, the summer split, expanded apartments, full city simulation and farming outside this release.
