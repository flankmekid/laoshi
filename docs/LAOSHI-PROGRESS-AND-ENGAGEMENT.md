# Laoshi · Seeing progress from day one

## Assignment for Claude Code

Read this whole brief in the Laoshi repo. Inspect the current working tree, including uncommitted changes, before asking questions. Start with an interview. Wait for Dawid's answers before editing code. Then implement the agreed scope, verify it and report what shipped. Preserve unrelated work. Do not publish, push, change live data or introduce billing as part of this brief.

The first user experience to fix is Study. A learner has just reviewed ten HSK 1 words, yet every bar says 0% and the only count is 0 / 300 known. Tomorrow, recalling those same words should feel different from meeting them today. In a month the learner should be able to point to a sentence they can now read or say.

## Interview first

Ask two or three questions per round in plain chat. Show a concrete outcome, recommend an answer and give the drawback. Challenge contradictions. Skip questions answered by the repo or the conversation. Keep a short decision log. If Dawid delegates a choice, use the proposed default below. End by summarizing the agreed experience, examples, first release and deferred work. Ask for one go-ahead, then execute the approved phases without stopping between routine steps.

**Round 1 · What should the bar promise?**

1. Ten words out of 300, each recalled once. Would you rather see “10 started · 0 known” with 3.3% of the vocabulary touched, or “10 learning · 0 known” with 1.2% weighted progress? The first is easy to explain but barely changes on day two. I recommend the second plus exact daily counts.
2. All ten get “Again” today. Should an honest attempt earn a small first step or only appear in today's activity? Recommend a small step once. Opening a card or revealing an answer alone earns nothing.
3. You forget a known word. May the bar shrink? Recommend showing the current state honestly, preserving earned milestones and emphasizing work done today. Ask whether a personal best would help.

**Round 2 · What counts as evidence?**

- Should independent listening, writing and lesson answers advance a specific word before it enters the review deck? Recommend yes where the word is unambiguous. Ask about hints, self-ratings and repeated easy exercises.
- Should a completed lesson move the vocabulary bar if it produced no word-level evidence? Recommend a separate daily accomplishment. Discuss what a conversation-only day should look like.
- If the profile estimates HSK 1 while the learner browses HSK 3, which band should the header describe? Recommend a stable estimate badge and explicit selected-band detail. Ask what “graduation” should mean when a test is passed early.

**Round 3 · How should Laoshi celebrate?**

- Rank the weekly calendar, perfect sessions, vocabulary milestones, room changes, friendship moments, monthly recap and graduation letter. Which belong in this release? Recommend progress and daily feedback first, then celebrations, then permanent rewards.
- Should Yue speak, change expression or quietly leave a note? How often? Recommend silent expression changes by default during study, with a single optional celebration after it.
- Should existing learners receive past unlocks? Recommend granting verifiable milestones quietly and offering one catch-up summary. Ask how much custom art is available, how custom teachers should behave and whether the letter should be authored or generated.

If release strategy comes up, ask which learning features must stay free. Recommend a free beta, earned-only coins and optional higher AI/voice allowances later. Measure usage before pricing. Keep sales, streak repairs, ads and paid progression out of this implementation.

## What already exists

Verify these against the checkout before implementing.

| Area | Read | Consequence |
| --- | --- | --- |
| Study | web/src/routes/study/+page.svelte | Band text and CSS width both round known coverage to a whole percent. The header uses estimate.progress. “Words I know” must remain exact. |
| Estimate | api/app/services/progress.py and estimate.py | Known and learning counts already exist. Learning currently means reps above zero and not known. Known coverage drives the 80% level threshold, test adjustments and 90% Chinese-only rule. The estimate's progress targets the next band, capped at 7–9. |
| Memory | supabase/migrations/0001_init.sql, api/app/schemas.py, web/src/routes/customize/+page.svelte | Known depends on estimated stability reaching the configured threshold and last rating other than Again. Default 21 days of stability is not an elapsed waiting period. Keep the trigger, settings and scheduler intact. |
| Evidence | api/app/services/learning.py | A review writes both review_logs and skill_events. Count it once. Ratings 1, 2, 3/4 map to fail, partial, success. Trace actual lesson, practice and handwriting IDs before crediting them. |
| Client | web/src/lib/hskProgress.ts, hskProgress.test.ts, app.test.ts, app.svelte.ts, types.ts | A two-tone helper already exists for the next band. Generalize it for any band. Check actual consumers. Also audit web/src/routes/study/test/[band]/+page.svelte. |
| Rewards | api/app/services/rewards.py, friendship.py, web/src/routes/progress/+page.svelte | Reuse existing study-day rules, monthly view, quests, claim ledger, friendship stages and stories. Seven lifetime study days can differ from seven consecutive days. |
| Feedback | web/src/lib/components/StudyRecap.svelte, RewardClaims.svelte, web/src/lib/audio.svelte.ts, web/DESIGN.md, docs/TONE.md | Inspect local changes. Reuse the completion seal, streak, balance animation, receipt, effect volume and speech safeguards. A progress fetch can settle rewards. Do not poll it for decorative updates. |

## Phase 1 · Make Study useful immediately

### Proposed scoring to debate

This is a display convention, not a probability of recall. Each word contributes its highest qualifying stage exactly once. Keep current known coverage and the existing learning field compatible. Use distinct study dates in the configured study timezone.

| Stage | Evidence | Contribution |
| --- | --- | ---: |
| Unseen | No qualifying attempt, passive exposure, import or reveal only | 0 |
| Started | At least one real graded attempt, including a miss, partial or hint | 0.10 |
| Recalled | Successful unassisted answer on one date | 0.35 |
| Recalled again | Successful unassisted answers on two different dates | 0.60 |
| Established | Successful unassisted answers on three or more dates, still below known | 0.80 |
| Known | Current authoritative known flag | 1.00 |

For each band, divide the sum of contributions by its actual word total. Zero total gives an empty state. A known word that lapses falls back to its supported stage. Historical successes below known represent work achieved, so they do not decay every night. Confirm this tradeoff. Repeated answers on one date cannot farm successive stages. A retry that moves a word from a miss to an independent success can improve its stage once. Never add XP, coins, streak length, time spent or raw chat volume to the fraction.

**Acceptance example for the screenshot** with 300 words and the same ten words throughout.

| Session | Weighted progress | Known | Daily evidence |
| --- | ---: | ---: | --- |
| First ten misses | 0.33% | 0 | 10 words practised |
| All ten independently recalled later that day | 1.17% | 0 | 10 recalled today |
| Recalled again tomorrow | 2.00% | 0 | 10 recalled on another day |
| Third successful day | 2.67% | 0 | 10 recalled on another day |
| All ten eventually known | 3.33% | 10 | Show transitions only if verified |

These are snapshots, not amounts to add. If all 300 words are established and none known, display 80% **study progress**, zero known and no automatic level change. Explicitly discuss that case in the interview. A day spent maintaining known words still deserves “12 words reviewed today” even if the fraction stays flat.

### Presentation

- Keep the seven compact band buttons, selected state, dictionary, search, band test and known filter. On each card show a single track with solid jade for known and a lighter, patterned segment for the weighted contribution of other practised words. Label the measure “Study progress”. Use exact counts such as “10 learning · 0 known” and show the denominator in selected detail.
- Show a selected-band line such as “Today you recalled 8 words and practised 2 more.” Use disjoint sets or independent labels. Link the counts to the relevant words when feasible. Give one useful next action drawn from the actual due queue or lesson path.
- Keep the estimated HSK badge separate. Replace ambiguous “% to next” with an explicitly named target and known count where appropriate. Explain test overrides and the final combined band. Passing a band test must never fabricate known words.
- Calculate widths from unrounded values. Show a decimal for small gains and “<0.1%” for tiny positive values. Never round an incomplete band to 100%. For subpixel fills use a start marker plus exact counts. Provide keyboard and touch access to “How this works” and a screen-reader label with band, counts and percentage. No hover-only explanations.
- Animate only confirmed changes once, from the last displayed state for this account and band. No replay on navigation, hydration or duplicate sync. Respect reduced motion, theme contrast and speech. Check 360 px mobile and 1440/2560 px desktop.

### Implementation

1. Trace data with fixtures first. Derive a single server-side per-user, per-word aggregate from accepted skill events linked to canonical word IDs. Join to the band dictionary and current known flags. Exclude exposures, unresolved words, ambiguous character matches and duplicate events. Fall back to Started for legacy reviewed rows missing evidence. Never infer a successful date from reps alone.
2. Return additive band summaries with stage counts, weighted fraction and daily distinct counts. Use a separate Study read if lifetime aggregation would slow every /api/me request. Keep scoring in one tested place. Scope queries to the signed-in user, group in bulk and check the query plan with realistic history. Prefer deriving from existing data before adding tables. Old cached payloads should show reliable counts without fabricated historical credit.
3. Use server study dates and original accepted timestamps for offline replay. Show pending activity separately until confirmed. Refresh the relevant data after lesson, review, practice and reconnect. Check the existing in-flight load guard for stale responses. Avoid cross-account cache leakage. Never sum two logs for the same attempt.
4. Today means distinct words attempted and distinct words independently recalled on that date. “Recalled again” requires a prior successful date. Do not claim daily known gains from current flags alone. If exact historical transitions are needed, propose a small event record and a migration plan first. Threshold edits must not be reported as today's learning.
5. Give non-vocabulary work a place in the existing Progress page and recap. Show an actual lesson finished, a character written from memory, a mistake corrected or a conversation completed when supported. Keep the strongest one or two observations visible. No wall of counters.

## Phase 2 · Make sessions memorable

- **Weekly calendar.** Use the existing month data for a Monday–Sunday strip. Stamp actual dates in cinnabar, leave future dates neutral and distinguish today. A rolling streak segment cannot substitute for calendar dates. Handle weeks crossing months and years.
- **Perfect sessions.** Offer one brief proud expression and seal variation for a fully attempted set of at least five objectively graded first-try successes without hints or skips. For self-rated reviews use factual language such as “You remembered all 8 cards” only when supported. No perfect score for an empty queue, abandoned set or retry loop. Combine competing celebrations into one recap.
- **Vocabulary milestones.** At 10, 50, 100, 250, 500 and 1,000 known words, show a small keepsake with real examples. Keep a permanent unlock after a lapse. Use stable per-user IDs and the existing claim rules. Do not pay a reward twice across devices or turn daily activity into a second currency.
- **Monthly recap.** Extend the current month view with study days, distinct words practised, independent recalls and a concrete example to revisit. Use actual history, label partial months and avoid invented comparisons. No paid model call on page load.

## Phase 3 · Let the room tell the story

- **Room.** Add a book to Yue's shelf at agreed milestones. Inspect actual scene layers, themes, mobile crops and art assets first. Preserve equipped cosmetics. If art is missing, agree on a small original SVG or a clearly scoped asset request. Never silently replace the room.
- **Friendship.** Surface existing friendship and story unlocks through a quiet invitation. Respect custom characters and opt-outs. No loss of affection from time away and no additional points for spending.
- **Graduation.** Define the trigger with Dawid. Recommend a distinct band-test celebration and a separate vocabulary completion keepsake. Avoid claims of official certification. A short letter from Yue should draw on verified familiar words, with optional pinyin, translation and tap-to-inspect. Validate the text against the learner's vocabulary, provide an authored fallback, store once and allow rereading. Never block graduation on AI availability or payment.

## Verification and delivery

- Add backend fixtures for the example table, hints, same-day repeats, overlapping evidence, lapses, threshold changes, tests overriding estimates, old accounts, missing IDs, time boundaries, offline replay, two users and concurrent claims. Assert unchanged scheduling, known counts and level decisions.
- Extend web helper and state tests. Check a single word in HSK 7–9, all-known, zero totals, stale payloads, selection versus estimate, account switching and reconnect. Test empty, skipped, perfect and mixed sessions. Validate calendar boundaries and one-time rewards.
- In api run the project virtual environment's Python with -m pytest targeting test_estimate, test_learning, test_lessons, test_achievements, test_review_queue and test_friendship under tests, plus new tests. In web run npm run check, npm test and npm run build. Use the actual repo scripts if they change.
- With a disposable learner, reproduce the empty screenshot, complete a short review, revisit Study, simulate a later study day in fixtures and verify a lapse. Check light/dark, keyboard, touch, reduced motion and muted effects. Provide before/after screenshots where available. State any unverified behavior.
- Deliver a short summary of agreed decisions, implemented phases, test results, migrations if any and deliberately deferred work. Never count a placeholder as a shipped feature.
