# Laoshi V2 implementation checklist

Resume point for any session. Brief: [handoff](LAOSHI-V2-HANDOFF.md), [experience](laoshi-experience.md), [PLAN 7.0](../PLAN.md).
Update this file as work lands. `[x]` means implemented and tested as described in the evidence section.

## Rules for this work

- Never run migrations or tests against the database in `.env`. `api/tests/conftest.py` blanks live credentials and starts an embedded Postgres (`pgserver`, dev dependency).
- No deploy, push or provider spend without the owner's authorization.

## Baseline (before V2, 2026-12-19)

- Backend offline: 118 passed, 4 skipped (3 live model, 1 database). Frontend: 47 passed, svelte-check clean.

## 1. Safe baseline

- [ ] Isolated Postgres test harness, additive migrations 0010–0013, preflight and rollback notes
- [ ] Study pagination guard
- [ ] Review writes: card version + event id, atomic
- [ ] Learner-only quotes, chunked extraction, rolling summaries, source links, forget/delete races
- [ ] Ownership: audio, uploads, memories, ledger

## 2. Connected practice

- [ ] Skill events and per-skill schedules, recognition backfill
- [ ] One queue, spacing, time budget, return diagnostic, stats, guided practice
- [ ] Chat word suggestions (3/day), approve/skip/undo
- [ ] Offline outbox and conflict handling

## 3. Yue's voice

- [ ] Persona, smooth immersion, corrections vs tips
- [ ] Streaming turns with one turn id, recovery, no duplicates
- [ ] Free chat first message, optional roleplay, images, search, teacher threads
- [ ] Memories UI, sensitive opt-in, forget on delete
- [ ] Budget reservation ($0.05 target, $0.15 cap)

## 4. Ink, lessons, Notebook

- [ ] Ink: watch, trace, recall, free write, gallery, export
- [ ] Three lessons with offline fallback
- [ ] Notebook, songs, sentence analysis, poetry, Traditional and Cantonese

## 5. Interface and artwork

- [ ] Yue renderer, rooms, outfits, acceptance grid
- [ ] Dock, desktop nav, focused mode, immersion
- [ ] XP, quests, achievements, currency, Moonlight
- [ ] Voice screen, service worker, logout cleanup

## Evidence, assumptions, open items

(see below as work lands)
