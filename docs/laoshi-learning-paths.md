# Laoshi conversations, lesson paths and rewards

The learner should be able to open Laoshi for two minutes, say something useful in Mandarin and come back tomorrow to use it in a different conversation. A longer session can join several of these moments together.

## What we’re changing

- Give Yue a much wider range of things to talk about. Keep free chat, roleplay and guided lessons easy to tell apart.
- Aim for about ten scenarios per HSK level. Introduce words as the learner needs them, with practice between introductions.
- Put claimable achievements within reach of Home. Add ways to earn coins and things worth saving for.

## What exists today

The three lessons in `api/app/content/lessons.json` open with 10–12 words. The player already handles listening, sentence tiles, writing, reading and scripted exchanges. It can reuse those exercises in a new order.

The five categories in `web/src/routes/chat/topic/+page.svelte` lead to 40 seed scenes plus generated and custom material. The scene service considers recent scenes, level and due words. The separate teacher invitation worker already uses remembered interests. It waits at least four days between invitations and fourteen after dismissal. A richer menu can give the learner more choice without sending more unsolicited messages.

The reward service pays achievements automatically when progress loads. Three daily quests and three weekly quests pay up to 275 coins a week before achievements. The shop has three items. The current HSK data combines levels 7–9.

## Proposed conversation experience

Keep the chat history accessible. Show three short suggestions above it, with a way to refresh them or browse everything. Opening a suggestion starts the chosen exchange. Browsing alone creates no thread.

| Choice | Example | Why it belongs |
| --- | --- | --- |
| Pick up a thread | “Did that song ever grow on you? I still like the first verse best.” | Refer to a song actually discussed, only when memory permits. |
| Try something new | “You can keep one sound from a rainy night. Traffic, a kettle, or the rain itself?” | Give Yue an opinion and make it easy to answer in a few words. |
| Use what you learned | “The noodle shop is out of rice. Can you change your order?” | Practise an earlier goal with one new twist. |

### Starter library

Draft 24 subjects in six groups. Give each at least three distinct starts, including an opinion, a small story or a choice with a consequence. Let the learner ask for another, hide a subject or write their own.

| Group | Subjects | Example |
| --- | --- | --- |
| Everyday life | Breakfast, routines, weather, pets | “What would make you get up an hour earlier?” |
| Friends and campus | Introductions, clubs, roommates, exams | “Your roommate practises guitar at midnight. What would you say?” |
| Music and stories | Songs, films, games, books | “Which game would you live in for a weekend?” |
| Out and about | Trains, street food, shopping, exploring | “We have one stop left. Do we get off for dumplings?” |
| Making things | Coding, photography, cooking, drawing | “What did you make that worked on the second try?” |
| Culture and opinions | Festivals, poetry, etiquette, disagreements | “Would you rather give a useful gift or a surprising one?” |

Use the same subject at different depths. At the beginner level Yue can ask “你喜欢猫吗？” with tap-to-reveal help. Later she can ask the learner to persuade a hesitant roommate to adopt a cat.

For a learner who recently discussed music, Yue could ask “You get one song for the train ride home. What’s playing?” If the learner replies “Moon Tang”, Yue can offer “我想听…” and let them finish with the title. Later, the same pattern returns in “我想吃…” at the noodle shop. Keep the conversation going if they would rather talk about the artist.

### Generation and safety checks

- Treat 80% generated as a possible mix across suggestions over time. Keep an authored option available, and fall back entirely to written starters on a cold start or budget failure. Cache small batches. Never call DeepSeek just because the user scrolls.
- Use the current band, an optional due word, recent topic history and permitted interest summaries. Avoid recently shown premises even if the wording changes. Invalidate personal suggestions on memory changes, deletion or opt-out. Keep personal batches private.
- Keep the existing invitation opt-out and quiet periods. Never imply a shared experience unless a permitted memory supports it. When live chat is unavailable, show the authored practice exchange and preserve the draft.

## Proposed lesson path

Show the current band, one clear Continue action and the next few steps on a compact vertical path. Expand a scenario to see its checkpoints. Keep the existing reading shelf, word browser and offline downloads reachable. Home resumes the same checkpoint as Learn.

### One worked example · Ordering food

| Checkpoint | What the learner does | New material |
| --- | --- | --- |
| At the counter | Hear the server and choose rice or noodles from a short menu. | 米饭, 面条 |
| Place an order | Build 我要面条。 Then hear a different order and select it. | 我要… |
| Something to drink | Answer 要水吗？ using the same pattern. | 水, 不要 |
| Fix a mix-up | The server brings rice. Correct the order with a hint available. | Reuse the earlier words |
| Try it with Yue | Order a meal and respond to one follow-up by text or voice. A scripted version works offline. | No required new words |
| Come back later | The next session opens with a different menu and one short recall prompt. | Review only |

Each checkpoint should take roughly 1–3 minutes. Show at most two or three unfamiliar items together, use them immediately, then repeat one in a later context. Keep the full glossary optional. Offer help after a miss, then change the prompt slightly. A glance at a word counts as exposure. Only an actual attempt supplies evidence for the relevant skill.

### Candidate scenario catalog

These are communicative goals to validate against the app’s actual vocabulary and grammar. Each row has ten starting points. The existing seven bands support 70 scenarios. Split the final row only if the underlying level data supports it.

| Band | Ten situations in suggested order |
| --- | --- |
| 1 | Meet a classmate · Introduce a friend · Talk about family · Pick a drink · Order lunch · Ask the price · Tell the time · Make plans · Find a place · Describe your day |
| 2 | Change a train · Buy clothes · Order for friends · Compare apartments · Invite someone over · Reschedule class · Visit a clinic · Ask about weather · Find a lost bag · Tell a weekend story |
| 3 | Check into a hotel · Return an item · Join a club · Explain a delay · Discuss a song · Ask for repairs · Give cooking instructions · Plan a trip · Resolve a misunderstanding · Recommend a film |
| 4 | Interview for work · Negotiate rent · Explain a custom · Compare travel routes · Give feedback · Handle a complaint · Present a project · Review a book · Debate screen time · Organize an event |
| 5 | Pitch an idea · Discuss a news story · Interpret a poem · Mediate a dispute · Defend a budget · Compare education systems · Explain a technical fault · Conduct an interview · Review a performance · Tell a story from two viewpoints |
| 6 | Chair a meeting · Challenge a claim · Summarize a lecture · Interpret irony · Negotiate a contract · Discuss urban planning · Critique a translation · Explain a trend · Defend an ethical choice · Deliver a closing argument |
| 7–9 | Moderate a panel · Analyze rhetoric · Adapt a speech · Compare literary voices · Reconcile accounts · Brief a team on research · Debate cultural preservation · Explain ambiguity · Draft a public response · Defend a thesis |

## Proposed coins and achievements

Home shows a small “2 rewards ready” action only when something is claimable. Open a sheet with the achievement, what earned it and the exact reward. Allow individual claims or Claim all. Keep the full history in Progress. Preserve automatic daily and weekly payouts.

| Event | Proposed coins | Limit |
| --- | ---: | --- |
| First successful scene objective, with help allowed | 10 | Once per scenario |
| Reuse yesterday’s phrase in a new prompt | 5 | Once per study day |
| Revisit a past mistake and correct it | 5 | Once per study day |
| Try three different conversation subjects | 20 | Once per study week |

At full participation, repeatable rewards rise from 275 to 365 per week. Two new scene clears bring that example to 385 before achievements. At a lighter pace of one 10-coin quest on four days, an 80-coin item takes two weeks. Treat these numbers as tuning targets.

Proposed shop tiers include 30–80 for ink colors, profile stamps or brush trails, 120–250 for paper sets, desk objects or ambient sound sets, and 400–700 for complete room scenes or Yue outfits. Preview before buying, equip immediately and allow free switching. Keep lessons, corrections, review and basic chat free.

## Implementation sequence and checks

1. **Connect one lesson to one conversation.** Convert Ordering food into resumable checkpoints. Give the lesson and its scene a shared stable identifier. Verify that Play with Yue always opens the right situation, including after reload. Test an offline scripted finish and a failed live start.
2. **Expand conversation choice.** Replace the five hardcoded choices with a shared catalog. Add the three suggestions, topic history and budget-aware batches. Test a new account, disabled memory, forgotten topics, exhausted budget and repeated refreshes.
3. **Build the path and migrate progress.** Version checkpoint IDs and map existing numeric positions, including offline writes queued by an older client. Preserve completed lessons and skipped status. Keep HSK estimates tied to vocabulary evidence. Verify two-device resume, stale sync and progress after a content reorder.
4. **Add claims and shop items.** Separate eligibility from payment. Reuse existing achievement ledger keys so paid achievements stay paid. Validate claims on the server in a transaction. Test simultaneous taps, retries, offline sync, skipped activities, insufficient funds, duplicate purchases and saved equipment.
5. **Expand and review content.** Check each scene for natural Mandarin, plausible distractors, available audio and a later recall opportunity. Test with short and long sessions. Track how often learners return, finish a scene, reuse a phrase unaided and see duplicate suggestions. Check inference cost against the existing daily target.

## Open questions

- How should learners move ahead when they already know a scenario?
- Which mix of personal follow-ups, discovery and guided conversation should Yue favor?
- Should rewards include optional story content or practical perks alongside cosmetics?
- Should the first release go deep on HSK 1 or cover several levels at once?
