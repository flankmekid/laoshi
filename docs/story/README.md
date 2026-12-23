# A Year in Hangzhou · Through winter

The playable story runs from P01 through W06. These files are the original treatments. The full playable scripts in `arrival.py`, `autumn.py` and `winter.py` include additional scenes, dialogue, and choices. Timings and Mandarin percentages below are targets from the treatments. They have not been measured in play.

## Reading order and learning progression

Lesson IDs appear in the current catalog. Only the first two have story gates. Later suggestions point to material worth borrowing. Check actual learner readiness before making any of them prerequisites. Percentages describe the intended share of spoken Mandarin after localization.

| Chapter | Mandarin | Lesson reference | What the player can do |
|---|---|---|---|
| [P01 · A New Contact](p01.md) | 5% | introductions | Reply to a greeting, hear the two tones, identify the city with Yue |
| [A01 · The Wrong Gate](a01.md) | 15% | city-navigation | Match a spoken direction to a visible exit |
| [A02 · Four Bare Walls](a02.md) | 16% | lost-bag, flats | Identify a bag and borrow what’s missing |
| [A03 · In Person](a03.md) | 20% | clock, weekend | Read Yue’s schedule and help on an outing |
| [A04 · Two Bowls](a04.md) | 23% | ordering-food | Order for two and clarify a topping |
| [A05 · The Chipped Cup](a05.md) | 26% | drink | Infer a regular’s preference from a gesture |
| [A06 · Rain Check](a06.md) | 30% | weather, plans | Ask for directions without Yue and arrange a return |
| [W01 · The First Cold Morning](w01.md) | 45% | clock, clothes | Repair a misunderstanding about a deadline |
| [W02 · A Seat by the Window](w02.md) | 48% | song, event | Explain a sound problem and respect recording permission |
| [W03 · A Long Way Home](w03.md) | 50% | recipe | Describe a flavor and put steps in order |
| [W04 · Things Left Unsaid](w04.md) | 53% | plans, book | Follow a schedule change and infer a motive in fiction |
| [W05 · One More Pair of Chopsticks](w05.md) | 56% | group-meal, invite | Count conditional answers while setting a table |
| [W06 · Fireworks](w06.md) | 60% | invite, plans | Recognize the opening exchange by ear and join in |

Keep the English scene text as the writing source. Brackets supply Mandarin opportunities and help. For the jump to winter, switch familiar shared tasks to Mandarin first. Give Yue’s difficult professional conversation room in English. Grandma speaks mainly Mandarin. Reduce automatic explanations as the player learns, keep captions, replay, optional pinyin and English accessible. Every missed exercise gives a useful clue and a route back. No clocks run against the learner. Keep private details optional and the protagonist unseen. Only the two apartments allow exploration.

## Choices and returns

| Origin | Consequence | Where the paths meet or return |
|---|---|---|
| P01 motivation and disclosure | Different lesson example, early laugh or delayed profile consultation | Montage, then Grandma’s introduction in A05 |
| P01 lake / food | Voice note at baggage claim, first Saturday outing and field recording | A03 invitation, alternate A04 entrance, A06 lake recognition, W02 sound check |
| A01 wait / find | Describe the print shop or follow the covered shortcut, keep the matching photo | Cross paths before the call, revisit in W01 and W06 |
| A02 carton | Bedside or window, change the dinner picture | Bag delivery, then recover the wrapper from the chosen picture in W03 |
| A04 help direction | Owe a listening favor or keep a clean take | Lunch, then distinct W02 sound checks |
| A05 visit activities | Tea, plants and meal each count once, watching is free | Gift at any third distinct completion. W05 can provide meal. No gift gate on the story |
| A06 picture / bus | Souvenir and different setup obligation | Return umbrella at W01, adapt to missing or pretested layout |
| W01 layout | Print rack or menu holders | Different work at W02 |
| W02 set | Instrumental ending or headphones and alternate song | Corrected program covers the permitted clip in W06 |
| W03 privacy and flavor | Send, draft or keep the evening private. Season the rice | Reply or shelf photo, W05 tasting |
| W04 question | Dates or reading strip | Either keeps the term intact. Bring the corresponding paper to W05 |
| W05 seat | Kitchen instructions or window reflection | W06 sink |
| W06 reply | Tease Yue or help her clear up | Same courtyard and invitation, different landing exchange |

## Continuity checks

Autumn introduces the volunteer at the gate, Xia at the door, the musician at the teahouse and Grandma in person at her stall. The first rainy walk brings the project group together. Distinguish the optional shared lunch in A03 from buying takeaway independently in A04. Preserve three cups throughout. Yue owns the expensive one. The upside-down one belongs at the stall. The celadon gift comes from Grandma’s cupboard.

| Saved pair | Volunteer thread | Musician thread |
|---|---|---|
| Ning and Yutong | Credits, signs and lettering | Room drawings and a disputed lyric |
| Ning and Yu | Credits, signs and lettering | Recording positions and the withheld ending |
| Haoran and Yutong | Exchange application and photographs | Room drawings and a disputed lyric |
| Haoran and Yu | Exchange application and photographs | Recording positions and the withheld ending |

Read each named alternative only for the saved role. Both friends attend the show and reunion. Either volunteer can visit either gate landmark. Either musician can play either set. Each route keeps the same learning tasks and reward types. Friendship routes are complete. Yue stays the sole teacher and a platonic friend.

Winter closes the borrowed umbrella, setup, recording, dinner and five-minute threads. Leave the bicycle invitation unanswered. Keep Haoran’s outcome, Yue’s decision about Lyon and the two manuscript endings for later. Reserve the window reversal and 慢慢来 for summer. The only other unfinished business should be optional visits.

## Production inventory

Checked under web/static/world/v2.4. Existing files include the window memory and thumbnail, gate wide and close views, gate photo plate, arrival images, painted expressions for both volunteers, map and room assets. Check the framing of arrival before using it as an airport. Verify existing source art before commissioning anything. Per-chapter production sections give the individual cues.

| Sequence | Additional material to locate or produce |
|---|---|
| Launch | Profile and application screens, cup and horse inserts, Grandma’s offscreen take, baggage belt and train, two PDFs, gate discoveries and photo crops, key reveal, room echo |
| Studio and Saturday | Box placements, wrapper, suitcase and courtyard, doorway and Xia, shared desk, lake and noodle outing recordings, Weekend |
| Autumn project | Shop and adjoining teahouse, musician expressions and rehearsal audio, stall and card players, rain and umbrella, Rainy Day |
| Winter show | Crew coat, display layouts, bar angles, program variants, original music and agreed excerpts |
| Winter at home | Grocery shelf, recipes, calendar and manuscript, family table, three gift activities, celadon insert, Festival, cast-safe photographs, courtyard and fireworks sounds |

## v2.4 implementation checkpoint

P01 and A01 live in `api/app/services/arrival.py`. The server starts new runs on version 2. Existing version 1 runs finish using the original script in `exchange.py`. Story answers are committed to the exchange save on chapter completion. A replay uses its own history and does not change the canonical outing, advice, keepsakes, cast or furnishings.

## Through winter

`api/app/services/autumn.py` contains A02–A06 and the repeatable stall visit, `winter.py` contains W01–W06, and `seasons.py` ties them to the save. Each new chapter opens after its predecessor. Practice happens inside the scene. The reader uses the saved pair, outing, disclosure and gate route. Keep node names and answer order stable for resumed runs. The exchange JSON stores chapter outcomes in `story_choices` and distinct stall activities in `visits`. W05 counts as supper. After A05, use Visit Grandma’s stall to finish any remaining activities, including after winter. Replaying a chapter never earns a second gift.

The reader uses 24 painted backgrounds, 24 expressions for four supporting characters and 19 illustrations you can enlarge. Memories and later scenes reflect earlier choices. The show and field recordings are described in dialogue. Recorded performances remain production work. Spring opens with the unanswered bicycle invitation.

The app ships the WebPs in `web/static/world/v2.5` and their index in `web/src/lib/winter-art.json`. To regenerate them from the repository root, run `node web/scripts/import-winter-art.mjs` with the original `art-inbox/v2.5/Final-Art` directory and its manifest.csv in place. The importer requires Playwright and Chromium. Set `PW` to an external Playwright package path or `CHROME_PATH` to a local Chromium executable if needed. Normal builds use the checked-in assets directly. Afterwards run `python art/install_cast.py` and `python art/install_scenes.py`, because the importer brings back the old pictures of Chen Yu, Chen Yutong, Grandma and the redrawn places and memories. Their redrawn expressions and both volunteers' are in `web/static/world/v2.6/cast`.

The four arrival paintings are now in `web/static/world/v2.4/story/a01`, with desktop and mobile paths in `web/src/lib/arrival-art.json`. To regenerate from the local originals, run `./web/scripts/import-arrival.ps1` from the repository root. The source folder is `art-inbox/v2.4/Gemini-Arrival`. Keep source art local. Check the artwork inventory test after replacing any image and review superseded exports before removing them.

Mandarin playback currently uses the configured speech provider on demand. Rebuild the TTS service with the API and web app for the new role mappings. The scene ambience is synthesized. The two gate paths use different location memories alongside the volunteer photo. Final character recordings, native-speaker review, timed playthroughs and physical iPhone checks remain open.

## Script format

The narrator is the player, in the first person and past tense. `api/app/services/scene.py` reads the scripts. One block is one save point and each line in it is one click. A line is narration unless it starts with a speaker, and Mandarin is written `{字|pinyin|meaning}` inside the sentence.

The reader fills a page with as many lines as fit and turns it when the next line does not. Answers appear only on the last line of a block that has a real choice. Voices are off by default. With them on, blocks marked `listening=True` hide their Mandarin until the player asks for it. The reader moves through text on its own and reports how far it got with `skip`.

## Music

`tune()` in `web/src/lib/story.ts` picks the track for each scene. The six tracks in `web/static/music` are by Kevin MacLeod (incompetech.com) under CC BY 4.0: Evening, Lobby Time, Morning, Pleasant Porridge, Shenyang and Water Lily. They were trimmed, levelled and re-encoded. The licence requires the credit, which the Stories page and the reader menu show.

## Stories page

`web/src/lib/chapters.ts` holds what the page shows around a chapter: the blurb, the recap of the player's choices, the memories and the people. A new chapter needs an entry in `BLURBS`, `SHOTS`, `OUTCOMES` and `caption`.

## Studio

`api/app/services/studio.py` lists every item with its place and price, and the chapters that give gifts. Gifts are worked out from finished chapters, so older saves receive them too. `layout` stores where each place's item stands and `styles` stores which version it is, with no entry for the plain one. `arrange()` in `web/src/lib/room.ts` previews the same placement rules, so change both together. The Mandarin words and sentences for the styles are in `room.ts` and still need a native reviewer.

## Compatibility and later production

- Canonical question values stay lake and food. Gate values stay wait and find. Key completion merges keepsakes. Never reroll cast or infer an old disclosure choice.
- Open production decisions include localization and native voice review, whether the later lesson suggestions match actual progression, which staged illustrations need new crops, and how the team will record the winter performance. Expand transitions during scripting and time both short and long branches before claiming 15–20 minutes.
- [Interview record and approvals](CONTINUITY.md) preserves the author's original lines and decisions.
