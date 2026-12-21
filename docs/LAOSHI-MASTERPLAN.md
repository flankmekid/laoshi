# Laoshi · The exchange year

A Mandarin learning app with a playable exchange year in Hangzhou. Aim for roughly 75% learning and 25% narrative across the experience. A learner with two minutes can still review, practise or chat immediately. Longer sessions offer a chance to use familiar words with people whose lives change.

This is the implementation brief. The Blender prototypes run today. The story engine, moderation changes, new navigation and economy below are planned work. Read [Story bible](STORY-BIBLE.md), [VN engine](VN-ENGINE.md), [Art direction](ART-DIRECTION.md) and [Blender pipeline](BLENDER-PIPELINE.md) before changing contracts.

## v2.4 delivery

Follow the [v2.4 implementation plan](LAOSHI-V2.4-PLAN.md) and [asset production checklist](LAOSHI-V2.4-ASSETS.md) on main. This milestone includes p01 and a01. Later chapters remain part of the wider exchange year.

## Product decisions

- Yue is the only teacher. Keep her name, identity and biography fixed. Cosmetics stay customizable. Replace the personality quiz with goals, interests, correction style, explanation detail, immersion, pace and optional background. Keep memory controls. Remove familiarity and personality presets from onboarding and Customize.
- Preserve existing records, paid cosmetics, lesson history and chat ownership. Inventory nonstandard personality strings before migration. Never silently overwrite them, merge transcripts, or reinterpret a custom character as Yue. Keep legacy history readable and let returning users deliberately associate future study with Yue. Preserve earned friendship credit with an explicit mapping and migration tests.
- A first-person university exchange student meets Yue online, then studies in Hangzhou. No visible protagonist. Background choices affect dialogue, never eligibility. Anyone can finish the year without dating.
- Offer an optional cast choice during onboarding or before the first introduction. Options are two women, two men, one of each with a choice of who fills each role, Surprise me and friendship only. Cast selection never opts anyone into dating. Keep both friends in every playthrough. Yue remains the sole teacher and permanently platonic. Lin Xia remains her childhood friend.
- The main path places story nodes between lesson groups. Stories opens a map with the same unlock state. No chapter blocks subsequent Mandarin study. Prerequisites run one way from learning into story.
- A chapter takes 15–20 minutes with resumable scenes. Short encounters take 30 seconds to three minutes. A year away causes at most one small ambient update. No skipped plot, expired invitations, decayed relationships or lost daily action opportunities.

## Navigation

| Surface | Primary action | Secondary details |
|---|---|---|
| Home | Continue learning | One invitation or resume point, dismissible |
| Learn | Complete lessons | Chapter node with progress toward missing skills |
| Stories | Explore Hangzhou | Path, contacts, photos and inventory in the location panel |
| Chat | Talk freely to Yue | Separate authored threads with choice replies for friends |
| Apartment | Tap a useful object | Hold or use Edit to replace an owned item |
| Customize | Change unlocked looks | Teaching and accessibility preferences |

Integrate messages and photos into the existing app. Avoid a second simulated phone. Stories replaces Notebook on the mobile dock. Keep Notebook in the header, Learn and bookshelves. Preserve Revise and quick practice access. Map details and reduced-motion behavior live in the art brief.

## Delivery sequence

| Phase | Work | Evidence needed to move on |
|---|---|---|
| 0 · Baseline | Snapshot current journeys, catalogue and progression. Define stable IDs and flags for Stories, map and apartments. | Existing accounts and fresh installs both reach Learn with flags off. |
| 1 · Conversation | Moderate input and output before display. Replace competing tone prompts. Add milestone and memory rules. | Voice, text, mixed-language, educational exceptions, opt-out and existing history tests pass. |
| 2 · Engine | Build content validator, prerequisite evaluator, versioned saves, choices, rewards and replay. | A complete fixture survives reconnect, double tap, another device and a release mid-scene. |
| 3 · First playable chapter | One online chapter, exchange reveal, map teaser, Mandarin audio, learning node and a short follow-up. | Learner can practise missing words, finish offline-capable content and resume study. |
| 4 · Arrival | Introduce the studio, first lesson at Yue’s, map, furniture slots, inventory and authored messages. | Furniture persists across devices. A missing render leaves every action reachable. |
| 5 · Seasonal releases | Ship chapters incrementally, testing each arc before releasing it. Introduce both potential partners early. | All platonic, romantic and summer paths reach valid checkpoints with comparable rewards. |

Build the shared systems first. Release chapters as independently versioned packs. Hide incomplete nodes behind a question mark without promising dates.

## Existing integration points

- Review api/app/services/prompts.py, friendship.py, chat.py, speech.py and routes/chats.py. The current six friendship levels and /friendship story chat openers are useful foundations. Preserve existing conversations when adding narrative chapters. A completed chat turn alone should never mark a chapter read.
- Inspect services/learning.py, progress.py, study.py and sync.py for evidence. Reuse stable lesson step IDs from migration 0015. Keep story credit separate from spaced repetition.
- Extend rewards.py and web/src/lib/cosmetics.ts in lockstep. Migration 0018 keepsakes record vocabulary milestones. Reserve separate IDs for story gifts so opening an old keepsake never pays twice.
- Adapt web/src/routes/learn, friendship, chat, customize and onboarding. Keep the existing study renderer working while a new apartment viewer is behind a flag.
- Use incremental database migrations, isolated accounts and test fixtures. Before enabling for existing users, dry-run ownership reconciliation and compare balances, lessons, sessions and unique grants. Roll back via flags while retaining saves.

## Release questions

Playtest the proposed 60% vocabulary floor alongside prerequisite lessons and the optional challenge. Use the low corner camera D for apartment previews. Review character names, voice rights, age eligibility and cultural details before publishing. Measure chapter starts, exits, resumes and subsequent practice using aggregate events only. Do not collect transcripts for funnel analytics.
