# Laoshi v2.4 · Asset production checklist

**Start here for Claude Code and Gemini / Nano Banana.** Work on main in E:\laoshi. Read [release plan](LAOSHI-V2.4-PLAN.md), [story bible](STORY-BIBLE.md), [art direction](ART-DIRECTION.md), [shared style](../art/style/STYLE.md) and [Blender pipeline](BLENDER-PIPELINE.md). Use the current art/blender toolkit, with laoshi-room and laoshi-object. Preserve the existing shipped art, old proofs and other work in progress. This document is a production brief. Checked rows indicate file verification only. Mark new rows complete after visual review and record the output path.

## 0 · Scope and routing

| Owner | Deliverables | First approval sample |
|---|---|---|
| Claude with Blender | Geometry, furniture and prop placement, lighting, D layers, V and portrait cameras, masks, map blockout, exports and checks | Empty studio, desk with lamp, one alternate lamp placement and night equivalent |
| Gemini / Nano Banana, as needed | Original cast portraits, expression sheets, illustrated gate, map finish, keepsake art and optional paintovers | Sheet A beside the existing Yue sprite and one daylight gate plate |
| App and content team | UI, typography, dialogue, translations, pronunciations, gestures, story state, audio, pack manifests and final device QA | A voiced line and a two-choice scene in both orientations |

Only send selected art references and the relevant prompt to the image tool. Never include player photos, profile information, secrets or private conversations. Keep generated images free of readable text. Add Chinese signs, messages and choice labels as reviewed app text. Preserve a reusable clean background before making composites.

### Copy into Claude Code

> Read docs/LAOSHI-V2.4-ASSETS.md and docs/LAOSHI-V2.4-PLAN.md in full. Work on main. Start with the audit and isolated output directory. Use the installed room and object skills and the current Blender v2 helpers. Preserve the seven full renders and all original art. Generate the least expensive proof of a movable lamp, its contact shadow and the empty apartment first. Inspect the images and correct visible faults. Implement the portrait camera, render every required variant, validate the stacks, export compact web assets and write the handoff manifest. Make a separate queue for any Gemini inputs with exact reference files. Continue all independent Blender work while illustrations are pending. Keep a log of completed IDs, paths, unresolved dependencies and actual checks. Never mark missing illustrations complete. Do not deploy.

## 1 · Audit before rendering

Run in PowerShell from the repository root.

```powershell
$env:BLENDER_BIN = 'E:\SteamLibrary\steamapps\common\Blender\blender.exe'
python art/blender/check.py player-D-day-full player-D-night-full yue-D-day-full yue-D-night-full yue-V-day-full yue-V-night-full tea-D-day-full
```

All following proof IDs are directories under art/renders with preview.png, scene.blend and manifest.json. The render directory is ignored by Git. A new clone needs the recipes, art/textures/sources.json and python art/textures/fetch.py, or a separately supplied source archive.

- [x] player-D-day-full and player-D-night-full · 1920 square. Furnished comparison targets only. They already contain Grandma's gift.
- [x] yue-D-day-full and yue-D-night-full · 1920 square. Use as the static visit scene with hotspots.
- [x] yue-V-day-full and yue-V-night-full · 1920 × 1080. Landscape dialogue backgrounds. Night artwork needs a separate rain effect if the script calls for rain.
- [x] tea-D-day-full · 1920 square. Use as the keepsake reference. The standalone camera is unsuitable for placement.
- [x] Preserve the nine original 960px player day proofs. They are shell, rug, desk, lamp, tea, books, plant, seat and bed. The checker compares size against the current 1920 full, so these do not constitute a validated release set. There are no matching night layers in the audited batch. Do not delete the unrelated older C proofs to make a global check pass. *Verified: art/renders matches art/production/v2.4/renders-baseline.sha256 (114 files); v2.4 renders into its own folder.*
- [ ] Record sources, texture credits, versions, seeds where available and publication rights. Preserve original comparison sheets in art/renders/comparison. Verify that every blend can resolve linked or packed textures from a clean checkout.

## 2 · Production safeguards and conventions

- [x] Add isolated variant output before changing recipes. The current launcher overwrites a folder keyed only by asset, view, time and layer. Add a batch root and variant key to run.py, stage.py and check.py, or run the unchanged tools in a separate production copy. Keep validation baselines beside each matching variant. Do not launch the sample 960 commands against the final folders. *Done: art/production/v2.4/ (release) and art/production/experimental/ (catalogue, atmospheres, masks), driven by produce.py.*
- [x] Use IDs such as player.d.day.lamp.desk_left and player.d.night.plant.floor_right.droop. Keep camera, resolution, pose and lighting in every job record. Preserve seed, sample count, recipe revision and source SHA-256. Resume only jobs whose complete inputs still match. *Done: produce.py job records keep camera, size, samples, lighting, recipe and source hashes; render resumes only changed jobs.*
- [x] Lock camera D, room scale, origin and canvas once for every compatible configuration. If framing currently depends on visible geometry, pin it to the reference shell. Test an empty room, both placements and the largest item with identical normalized landmarks. Do not fit each item independently. *Done: camera D is pinned to the shell (framed_by), one canvas for every layer, placement and lighting.*
- [x] Use 960 square for staging. Final D masters are 1920 square RGBA at 512 samples. V masters are 1920 × 1080. Add P at 1080 × 1920, independently staged. V exists, P does not. Keep editable scene sources, lossless PNG and metadata separate from WebP delivery. *Done: D masters 1920 at 512 samples, V 1920 × 1080, P 1080 × 1920 staged separately; WebP delivery kept apart from the PNG masters.*
- [ ] Track unfinished work with ID, owner, required or optional, source path, variant, runtime path, license, checksum, reviewer and state. Suggested states are planned, proof, rendered, visually approved, integrated and device-tested.

## 3 · Claude / Blender · Player apartment

### Geometry, ownership and positions

The following is a proposed minimum catalogue. Each count is per light state. Render every row in day and night. A position is a separately lit and projected variant. The remove action hides the item. Never bake an optional reward into a permanent surface.

| Check | ID | Placement and state | Per light | Source and purpose |
|---|---|---|---:|---|
| [ ] | shell | Bare studio, back window, exterior, trim and base flooring | 1 | Remove scroll from the current shell section. No reward props or leftover shadows. |
| [ ] | desk | back_center | 1 | Starter. Writing desk, Learn |
| [ ] | seat | desk_front | 1 | Starter stool, sit or inspect |
| [ ] | bed | left | 1 | Starter bed including existing sage bedding, lighting |
| [ ] | books | right | 1 | Starter case and contents, Notebook |
| [ ] | lamp | desk_left, desk_right | 2 | Starter paper lamp, lighting |
| [ ] | rug | center | 1 | Coin furnishing, woven rug |
| [ ] | scroll | wall_back, wall_left | 2 | Coin furnishing, handwriting |
| [ ] | plant | floor_right, floor_left, each with young, growing, mature and droop | 8 | Coin furnishing, watering and recovery |
| [ ] | tea | desk_left, desk_right | 2 | Future Grandma gift. Produce for QA, keep locked and hidden in v2.4. |
| [ ] | renovation_trim | alternate skirting and window trim | 1 | Proposed coin upgrade. Cover original trim cleanly or use a mutually exclusive shell variant. |

**Budget** · 21 layer variants per light, 42 total. Of these, 38 are launch-facing and four are future tea tests. This excludes validation composites, thumbnails, masks and optional effects. Starter inventory is exactly desk, seat, bed, books and lamp. The five-item starter scene needs its own day and night fallback.

- [ ] Use section with the correct receiving host. Move the scroll into an independent wall section. Keep lamp and tea on desk. Wall and floor sockets use shell. Verify floor_left clears the bed and wall_left clears the headboard. Adjust the authored anchor before final rendering if either overlaps.
- [x] Do not allow tea and lamp to occupy the same socket. Snap to compatible positions, preview conflicts and let the user cancel. The existing light.pool is tied to one location. Bake a neutral night base and separate correctly masked light contributions for both lamp positions, or render complete matching lamp-state bases. No residual pool after moving a lamp. *Done: tea and a lit lamp never share a socket; each lamp position has a complete lighting set (night_lamp_left, night_lamp_right).*
- [x] Export two localized lamp pool overlays if using additive light. Validate changed light on floor, desk and adjacent props. Keep glow separate from regular alpha shadows. Explicitly record blend mode. Test lights off and reduced motion. *Not needed for the release: complete lamp-state sets are used instead of additive pools. The experimental lamp_switch overlay records its blend mode.*
- [x] Build at least four 1920 full reference renders, starter and dressed in day and night. Add paired alternate-placement references at proof resolution. Dressed QA renders may include future tea. Only starter fallback is safe to show a new account. *Done: starter, dressed and alternate references in day and night; all stacks under 2.55/255 (validation/report.json).*
- [x] Preserve section order and render shadow receivers in context. Use shell, architectural upgrade, wall decoration, rug, rear furnishings, tabletop props and foreground pieces as a starting order. Record the final tested draw order per placement. Check occlusion where bed, plant, seat and rug meet. *Done: draw order is recorded per layer (`order`); shadows render in context.*
- [x] Export 10 transparent catalogue thumbnails at 512 square, then 128 and 256 WebP. IDs are desk, seat, bed, books, lamp, rug, scroll, plant, tea and renovation_trim. Use one neutral angle and padding. No lock symbols or prices baked in. *Done: 10 thumbnails at 512, exported as 128 and 256 WebP.*
- [x] Author one visible hit polygon per distinct interactive placement. Reuse across day and night only after confirming alignment. Ignore shadow pixels. Slot UV marks an anchor, often on the floor. Provide an accessible object list and distinct keyboard labels. *Done: hit polygons per placement and lighting in the manifest, with alt text.*

### Interaction dictionary

Verify localization with a Mandarin reviewer. Keep the existing notebook IDs when available. Resolve by written form and sense before creating a new entry.

| ID | Display | Pinyin | Example |
|---|---|---|---|
| desk | 书桌 | shūzhuō | 书桌上有一本书。 |
| seat | 凳子 | dèngzi | 这张凳子很轻。 |
| bed | 床 | chuáng | 我想睡觉了。 |
| books | 书架 | shūjià | 书架上有很多书。 |
| lamp | 台灯 | táidēng | 请打开台灯。 |
| rug | 地毯 | dìtǎn | 地毯很软。 |
| scroll | 挂画 | guàhuà | 我喜欢这幅挂画。 |
| plant | 盆栽 | pénzāi | 我给盆栽浇水。 |
| tea | 茶具 | chájù | 这是奶奶送的茶具。 |
| renovation_trim | 窗框 | chuāngkuàng | 窗框是木头做的。 |
| journal | 笔记本 | bǐjìběn | 我把生词写在笔记本上。 |
| mug | 马克杯 | mǎkèbēi | 马克杯里有茶。 |

- [ ] Add English gloss and example translation, reviewed word and sentence audio, inspect icon and optional notebook link for all 12 entries. Store encounter credit separately. No mastery credit from a tap.

## 4 · Claude / Blender · Yue and story locations

- [x] Export both existing D study views. Author desk, journal, mug and shelf hotspots. Keep Yue's original illustrated Home and its equipped cosmetics intact. The visit view needs no movable furniture in v2.4. *Done: Yue D day and night with desk, seat, journal, mug and books hotspots.*
- [x] Reuse both Yue V masters. Add day and night P compositions with the left window, neutral center and low right bookcase. Check Yue's hair, glasses and hands at the dialogue boundary. Use the existing portrait illustration as composition guidance. Do not center-crop V. *Done: Yue P day and night staged separately from V.*
- [x] Create arrival V and P backgrounds for the player's studio in daylight. Use the starter state. Leave space for the key handover. No unearned tea set, rug, scroll, plant or upgrade. A later repeat visit uses the live D room. *Done (pending approval): a01 arrival V and P in the starter state.*
- [x] Produce one campus gate establishing scene and a closer meeting scene, each V and P. Reuse geometry and signage anchors. Include a distinct left and right route, a recognizable bakery and a clear spot for the volunteer. Blank signs get UI labels later. *Done (pending approval): gate wide and close, V and P.*
- [x] Make a small Hangzhou map blockout with lake, campus, player studio and Yue's study, plus a single unknown silhouette. Export an unlabeled art plate with normalized anchor coordinates and safe zones for sidebar and bottom sheet. Use an illustrated finish if Blender alone looks inconsistent. No need for the full future city. *Done (pending approval): map blockout with anchors and safe zones; Gemini paintover request G02.map queued.*
- [x] Export window/glass masks for ambient rain and foliage, desk edge masks where a sprite passes behind furniture, and lantern/lighting masks as needed. Match camera and orientation. Check layer clipping with the tallest character. Use a static alternative for each effect. *Done: window, glass, foliage, curtain, shade and leaf masks plus anchors (masks in v2.4; experimental set in art/production/experimental).*

## 5 · Gemini / Nano Banana · Illustration queue

Start after naming and composition are locked. Use existing assets whenever the visual holds up. The following prompts are standalone starting points. Attach approved local references manually. If Blender already supplies an approved background, skip its paintover. Match the original Laoshi character art and its subdued illustrated setting.

### G01 · Volunteer identities, required

- [ ] Attach web/static/yue/v1/welcome.png, listen.png and study-landscape.jpg, then the approved gate plate. Review the left cell of sheet A for each volunteer. Compare scale, proportions, contrast, hair and shadow to Yue. Keep both names, visual identities and voices distinct.
- [ ] Lin Haoran 林浩然, 21, male. Proposed styling is short dark hair, a muted slate overshirt, light tee and a compact camera on a rust strap. Easy smile, a little too confident with directions.
- [ ] Xu Ning 徐宁, 21, female. Proposed styling is a dark chin-length bob, a sage field jacket, canvas bag and a small camera. Observant, quick to notice shop signs. Keep her distinct from Yue.
- [ ] Generate two 2304 x 1024 PNG sheets per volunteer. Each sheet has one row of three equal 768 x 1024 cells. Use the numbered attachments and exact prompt in each `art/production/v2.4/queue/G01.<character>.sheet-*/` folder.
- [ ] **Sheet A** runs neutral, delighted, amused from left to right. Review the design and alignment. Save the accepted sheet as `<character>-sheet-a.png` in `art/production/v2.4/incoming/` and rerun `python art/production/queue.py`.
- [ ] **Sheet B** runs surprised, concerned, annoyed from left to right. Attach the same volunteer's sheet A from the rebuilt folder. Save as `<character>-sheet-b.png`. Overlay each cell on the neutral at 50% to check registration.
- [ ] Preserve the sheets. Split at x = 768 and 1536 using the cell names in `request.json`. Remove any magenta backing and check hair edges. Deliver 12 transparent 768 x 1024 PNG masters matching Yue's bottom-center pivot. Export 12 WebPs and two contact portraits at 256 square.
- [ ] Only one volunteer loads per playthrough. No musician sprites in this release. Reuse Yue's existing 12 poses and face atlas. No regeneration of existing looks. Check both character choices against the same gate scene.

### G02 · Gate and map, optional paintovers

- [ ] If needed, supply Claude's gate compositions as locked references. Generate the wide establishing and medium conversation images independently for both orientations. Check identical gate motifs, trees, bakery awning and pavement direction. Keep required location text as UI assets.
- [ ] If needed, paint the map over the approved blockout. One high-resolution master around 3072 square, with mobile and desktop framing guides. Export 1024 and 2048 variants. Keep landmarks on their original anchors. Separate marker art from the map.

**Gate prompt**

> Paint over the attached camera blockout, retaining its architecture, camera, scale and paths. Early autumn in Hangzhou, a university gate, a plane tree casting dappled light, an understated bakery awning and parked bicycles. Match the attached study painting's muted plaster, charcoal trim, green-grey leaves, softened distant buildings and restrained linework. Keep the volunteer's standing area and bottom dialogue area uncluttered. No people, readable letters, logos, decorative borders or UI.

**Map prompt**

> Use the attached lake and street blockout as a fixed layout. Render a quiet miniature illustrated Hangzhou neighborhood in early autumn, with ink-grey roof tiles, warm paper paths, muted jade water and a few terracotta details. Keep campus, apartment and study on their exact marked centers, but remove guide markers from final art. Leave generous edges for panning and the lower sheet. No text, pins, portraits or unexplored landmarks.

### G03 · Keepsakes and story inserts

- [ ] p01 window memory, one wide clean image plus thumbnail. Prefer a crop of the approved window render. Keep the reveal visible in portrait.
- [ ] a01 gate photo, two variants plus thumbnails. Haoran's thumb obscures the gate number. Ning's version centers the bakery. Both must still support the same directions exercise. Add number and hint overlays in app code.
- [x] Studio key, one isolated transparent master and icon. Use Blender for the metal key and simple tag. Optional Gemini finish only if it improves continuity. *Done (pending approval): Blender studio key master and icon.*
- [ ] Acceptance email, tutor listing, two voice notes, transit card, gate signs and arrival prompt are accessible Svelte layouts. Use fictional data and no real university branding. Avoid generated text inside illustrations.

**Photo prompt**

> Use the attached approved gate plate as the same place at the same time. Create a casual phone photograph from a student's viewpoint. [Haoran version: a slightly out-of-focus thumb crosses the upper gate sign, leaving the gate recognizable. Ning version: the bakery awning is centered with a glimpse of the gate.] Match the same railings, trees, light and paving. No visible faces, lettering, messaging UI or watermark.

## 6 · Story, UI, animation and sound

- [ ] **p01** Tutor listing, connection check, introductions, city voice notes, exchange email, window reveal and first question. Branch lake or food. Save photo once. Reuse study day and evening. No physical apartment until a01.
- [ ] **a01** Arrival, volunteer contact, missed gate, directions, request help or find gate independently, p01 callback, studio key and furnishing tutorial. Check both volunteers × two p01 callbacks × two gate choices, eight paths. Share neutral lines. Grant the key once.
- [ ] For each chapter ship a reviewed node script, version, stable IDs, cues, expressions, camera IDs, choice strings, exercise answers, tips, pinyin, translation, alt text, transcript, autosave markers, fallback paths and reward IDs. Time each path at 15–20 minutes including interactions. Story choices never count as incorrect Mandarin.
- [ ] Reuse existing icons first. Fill gaps with SVGs for Stories, map, chapter, locked question mark, resume, contact, photo, key, inspect, edit, place, cancel, rotate position, remove, reset, water, lighting, battery saver, dialogue log, autoplay, replay and mute. Use existing paper, jade, cinnabar and sand tokens. Keep unknown markers spoiler-free and distinguish states without color.
- [ ] App motion includes location fade, lamp glow, short leaf sway with watering droplets, lighting crossfade, book movement, desk highlight, gift steam, optional dust and rain. Use GSAP/PixiJS where available. Do not animate a book baked into a flat background without an isolated patch. Provide reduced-motion and battery-saver states.
- [ ] Assign and review three permitted Mandarin voices, Yue and both volunteers. Bake authored lines by stable line ID, speaker, version and pronunciation override. Generate only after text lock. Track each clip's duration, transcript, volume, rights and fallback. Avoid speaking freeform profile data. Count voiced nodes from the final scripts rather than estimating a fixed clip count.
- [ ] Record or license five seamless ambient beds, quiet study, rain, station, campus and apartment. Prepare short cues for incoming message, call connection, email, photo, key, door, page, switch, watering, placement, purchase and chapter completion. Reuse existing cues where suitable. Two optional music loops cover the window reveal and arrival. Duck under voices, honor mute and stop on navigation. Verify iPhone playback after explicit interaction.
- [ ] Supply one audio index with browser-compatible files, captions, source and license. Never require live TTS for chapter progression. Preserve all text and choices when sound is absent.

## 7 · Package, compare and sign off

- [ ] Source assets stay in art. Export approved runtime assets under web/static/world/v2.4/ in rooms, story, cast, map, items, fx and audio folders. Store a versioned public manifest and per-pack indexes. Never publish .blend, development manifests with device details, unapproved art, secrets or personalized data.
- [x] Export color-managed sRGB WebP with alpha, desktop and mobile sizes. Trim transparent margins on layers while recording original canvas, crop offset and scale. Restore full-frame registration before drawing. Never stretch individual crops to the room size. Test edges on both themes. *Done: sRGB WebP, desktop and mobile, trimmed with canvas, crop and scale recorded.*
- [x] Each runtime entry needs stable ID, hashed URL, size in bytes, dimensions, aspect, variant, lighting, host, socket, pivot, crop rect, hit polygon, draw order, ownership key, action, localized alt text, fallback, checksum and source record. Use nulls where irrelevant. Keep exact private grant decisions server-side. *Done in the staged manifest: id, URL, bytes, size, sha256, lighting, host, socket, pivot, crop, hit, order, ownership, action and alt.*
- [ ] Add the new public path to web/src/service-worker.ts with a new art cache version and hashed URLs. Fetch on demand. Do not preload every character, lighting state or chapter. Keep previous Home and /notebook functional offline. Test from an installed v2.3 cache.
- [x] Run named Blender checks against matching full and layer variants. Check day and night compositing on a common canvas against matching reference PNGs. Proposed target is mean absolute error below 2.55/255 on the room area, with visual inspection at edges and contact points. The earlier 1.6/255 result applies to a daytime proof only. *Done: produce.py validate; all seven release references pass (0.71–2.52/255).*
- [ ] At 360 and 390 CSS pixels, landscape phone, tablet and desktop, verify dialogue safety, map sheet, furniture selection, layer seams, ownership, orientation changes, low power, offline resume, missing assets and all eight arrival paths. Test for decoded texture memory growth across repeated switches.
- [ ] Deliver before/after contact sheets, a missing-file report, final manifest, rights ledger, measured download sizes, validation output, known exceptions and a clean-checkout reproduction command. Mark unchecked work honestly.

## Deferred beyond v2.4

Grandma, Lin Xia, Camille and both musician variants need 30 additional sprites across five identities later. Reserve their IDs now. Also defer the full Hangzhou city, teahouse, café, expanded homes, park, jazz bar, seasonal variants, spring romance scenes, record player and branching summer assets. Keep existing paid outfits available. Story delivery of Weekend, Rainy Day, Festival and Hanfu belongs to their later chapters.
