---
name: laoshi-art
description: Plan, prompt, review and install Laoshi's drawn art (character sprites, story backgrounds, memories) made with local Anima or web Gemini, including the batch slop score. Use for new characters, expressions, scenes, redraws and any returned images.
---

# Drawn art

Run from the Laoshi repository root. Generate locally with Anima first. The user can also generate in web Gemini by hand, because the API costs too much and `agy` runs out after about ten images. Never drive gemini.google.com with browser tools: its robots.txt disallows `/app/` and Google's terms forbid automated access that ignores it. For Gemini, make each picture one paste and give the results one folder to land in.

## 1. Interview

Ask in rounds, with a recommendation for each question. Read the scene in `api/app/services` first and look facts up yourself. Agree on:

- What the person wants, how they stand, and one unflattering or odd physical detail.
- An outline that stays recognisable as a black shape next to the rest of the cast.
- For a place or memory, the exact line of script it belongs to, the one thing to look at, and where the light comes from.
- References. Find some if the user has none. Describe their traits in prompts and never name a living artist.

## 2. Master, then variants

Work in stages, as `art/style/gemini-skill.md` sets out: thumbnails, one finished picture, then edits that change one thing. Get one approved image per character or place before asking for variants.

- **Sprites:** three or four different poses per character. For expressions, send back the approved pose and ask for a change to the face only. Never use another cast member as a face reference.
- **Backgrounds:** draw freely with Anima, as set out in "Backgrounds" below. For Gemini, block the room out in Blender with the laoshi-room skill and send that as the layout.
- **Memories:** draw a moment with something happening in it. An object centred on a table is a product shot.
- **Text:** ask for none, then set real Chinese in the app or during import.

## 3. Build the batch

Work in `art-inbox/batches/NAME`, which stays out of git. Use a new chat for each picture. In the ink test, a second take in the same chat pasted the first take's head and changed only the arms.

- For Gemini, one text file per image, starting with a copy of `art/style/gemini-skill.md` and ending with the stage, moment, people, place and look. `look-test` is the model to copy.
- `send/`: references to attach, only when a picture needs one. A style reference also copies its face, so never attach one character while designing another.
- `returns/`: where the user drops the downloads under any name.

Write prompts from the script's own details. Phrases such as "neutral pose", "arms relaxed" and "no props" produced the interchangeable v2.5 cast. Put sprites on flat magenta or green, whichever is absent from the character.

### Local generation

Work in small batches and look at each picture as it lands. New pictures wait in `art-inbox` until the user picks them. `"rest": N` in `jobs.json` idles the GPU for N seconds after each picture.

Let Anima compose. Pictures that trace old Gemini lines keep Gemini's stiffness, which the user reads as AI. Freely composed ones have better light, hair and posture.

- Backgrounds: start without a guide and follow "Backgrounds" below. If chairs and tables fuse after several seeds, use a render of the Blender room as the `guide`, with `"contrast": true`, strength 0.8, `until` 0.85 and `change` 1.
- Night view of a finished room: use the day picture as the `guide` with strength 0.75, `until` 0.7 and `change` 0.92. Compare the furniture afterwards, because drawers and mugs change.
- To replace a broken object, paint a rough coloured version of the new one first, then use `--redraw`. A redraw over bare table leaves it empty.
- Look at the guide first. The faults in the render come out in the picture: chairs that faced away from their tables were painted fused to them. Anima also fills a dark or empty area with invented furniture, so crop it off or put a real table there. Exteriors without chairs come out well with no guide.
- Characters and memories: no `guide`. Tracing or hinting an old sprite makes them flat. Describe the pose instead.
- The user's target look is the Yue rain memory (`art-inbox/best/memory-yue-rain.png`): thin crisp lines, clean flat shadows, deep dark corners and one main colour. Glossy skin, airbrushed shading, shiny lips and glow read as AI to them.
- `limited palette`, `hard window light` and a named `shaft of sunlight` can turn a memory into flat neon art. When a memory comes out flat or too bright, darken it by hand and blend it with the repair pass below at `change` 0.45. Check the window afterwards, because rain can turn into black lines.
- Memories: `dim lighting, window light, shadow, foreground blur`, one main colour for the room, and a place that says something about the person.
- Work in rounds: generate, reject, then build the next round on the best survivors. `art/train.py` can teach Anima a character from approved Anima pictures. Never train on Gemini pictures.
- A memory is a moment from the script with a person in it. The old ones were all objects on a table.
- Anima drifts to Japan. `yunomi` and `tea stall` give Japanese streets, so write `old chinese street, hangzhou, white plaster walls, grey brick, dark roof tiles`. Teahouse windows come out as paper screens: check for a Chinese lattice.
- Words are taken literally: `crow's feet` drew crows. Ask for `small white handleless teacups` with `cup handle, saucer, teapot` in the negative prompt. If a hand touches something, add `motion lines, emphasis lines` there too.
- Add a photo, page of writing or framed picture afterwards from a real image. Anima leaves them as grey shapes.
- Memories: tilt the camera or look from above, behind something or from the side. Face-on views came out stiff.
- Street traffic comes out European or as old vans. Paint a flat bus in the right perspective behind the glass, then run the repair pass.
- When two redraws of one guide each get a different part right, combine them by script instead of drawing again.
- For a second state of a place, such as a firework or a lit lamp, put the new light onto the finished picture. A redraw moves windows and props, so the app couldn't fade between the two.
- Never leave a hand-painted patch as the last step. The user spotted a flat grey house, a broken cup foot and a tangled rail at once. Paint the right shape, then redraw just that box with `--redraw` at strength 0.4.
- Name every object at the edges and behind leaves or glass too. Give a pipe, beam or rail a clear start and end, or let it leave the frame.
- Keep chairs apart. Hide any that overlap another chair or table in the guide.
- Name everything visible in a guide, or erase its lines. An unnamed bag strap became a ruler, because "tape measure" was the only long object in the prompt.
- Never name a long thin object such as a tape measure in the main picture. It spreads along every long line. One word also leaks across the room: "kitchen" put a sink under the window.
- Sprites are drawn flat, because the app adds the light. Follow "Sprites" below. `window light` paints a window on the backdrop.
- Light and jewellery words land on the nearest object: `amber lantern glow` hung a lantern from Yue's hair stick.
- Put tiny items back from the original with `--restore`, using a tight box that touches no other edge.

#### Backgrounds

The user wants backgrounds to get the same care as the characters, with scores under 20, ideally under 15. The target is `art-inbox/approved/scenes/a04-arch.png`, which scored 12.

1. Read every script line set in the place. List what people use, mention, point at or hear there, and draw those things. The old teahouse passed review without the fridge that its whole scene is about.
2. Start the prompt with `masterpiece, best quality, safe, no humans, tsukihime (remake), type-moon, game cg, scenery` and end it with `from side, eye level, flat color, extra thin lineart, clean lineart, crisp flat shadow shapes, muted colors`. Sprites stand in front of these pictures, so a high camera makes them float.
3. Ask for one clear light, a wall in cool shadow, one passage that is nearly black and a dark beam or post close to the camera. Pictures without real darks scored 28.
4. Draw three or four compositions with a few seeds each, then build the next round on the best one.
5. Repair by script. Multiply the tones instead of filling an area flat, because a fill eats the line edges. Then run the picture as its own `guide` with strength 0.6, `until` 0.6 and `change` 0.22 to 0.38.
6. Look at it with the reader's dark overlay and text on desktop and phone. Set the phone crop in `art/install_scenes.py`.

#### Sprites

The user rejected sprites with painted light: every pose had different random shadow shapes. The same shading is fine in memories.

The target is `art-inbox/best/yue-cup-flat.png` and the two `yue-style-*.png` beside it, which the user called "genius": one flat colour per material, thin clean lines, no drawn shadows. Give each pose something from that person's day to do or carry, such as Yue serving tea or Xia with a poster tube.

1. Draw the pose straight from the prompt, without a guide. End the prompt with `flat color, no shading, unshaded, solid color fills, thin even lineart, clean lineart, cowboy shot, simple background, plain light grey background`. Put `cel shading, shading, shadow, black shadow, gradient, white outline` in the negative prompt. Keep going until the hands and posture are right.
2. If shadows, odd trouser folds or a white outline remain, paint them over with the plain colour of the cloth and close the lines. Use that picture as its own `guide` with strength 0.6, `until` 0.6 and `change` 0.35 to 0.45. Trousers need only the fly, one crease per leg and a pocket line. The user notices extra folds at the seat and crotch.
3. For Yue, paint the hair stick out of the guide, remove it from the prompt and add `hair stick, hair ornament, bun cover, headwear, hair ribbon` to the negative prompt. Anima lays it across the bun or leaves a stub.
4. Compare it with that person's other poses and repair by hand what differs: cloth, eye and button colours, sash, hem, pleats, loose dark shapes, and big cast shadows such as the one under crossed arms. Yue has jade eyes and a beauty mark under her left eye, which is on the viewer's right. It sits about 0.6 of the way from the eye to the mouth and follows the tilt of the head. `art-inbox/approved/face-scripts/moles.json` records the drawn and the right place for each pose, and `yue_faces.py` moves it. She wears the same thin bronze glasses with a dark edge in every outfit except moonlight, which has none. `glasses.json` beside it holds their lines for each pose and `yue_faces.py` draws them, on the open eyes and over the lids; a new pose needs its lines added there. Her bun is always low, at the nape, with no loose strands. Xia always has rough tufts: one at the forehead, two or three at the crown, one at each side and flicked ends.
   To fix the hair, paint the new shape roughly over the guide and redraw. Add `shiny hair, hair highlights, glossy hair, stray hair` to the negative prompt, and paint old shine out of the guide first or it comes back.
   To fix ragged eyes, paint clean round irises over them, end every brow and lash at the edge of the hair, and draw broken strand edges again. Then use `--redraw` around the fringe and both eyes with strength 0.3. Marks left in the guide come back as dots and stitches.
   For a new outfit, put `coloring book, evenly filled plain clothes, no shading, unshaded` in the prompt and `dark folds, shaded folds, black folds, holding book, speech bubble` in the negative prompt. Draw small repeated parts such as frog buttons by script. Use one seed for all poses: with seed 1, the head, clothes and colours matched across almost the whole set. Redraw broken pleats as smooth fitted curves.
   Hand repairs leave rough lines. Run the repaired picture as its own `guide` with strength 0.6, `until` 0.6 and `change` 0.42 to redraw them cleanly. Skip this for Yue's long skirt, because it leaves gaps in the pleats.
5. Run `python art/sprite.py DRAWING.png OUT`, with `--stick X Y TILT` at the middle of Yue's bun and a tilt of 2.6 or -2.6. It also hangs her jade bead and tassel from the end. Check that the stick goes in one side of the bun and points out of the other, or is hidden behind the head.
6. Look at `OUT-base.png` enlarged on a dark blue background. Pale specks on the outline, or backdrop left between hair, arms and body, only show there.

`OUT-base.png` goes to the app and gets scored. `OUT-lit.png` only shows the user how it looks with light. Don't score it, because the added light counts as patches.

**Every picture is checked in enlarged sections before the user sees it. One fault rejects it, however good the mood is.** In each section, name the objects and check that:

- each chair and table has all its legs, both back posts, a complete rail, and legs that reach the floor
- sizes are believable: a table reaches a standing adult's hip, a seat reaches the knee, a door clears the head, an adult is seven to eight heads tall with hands as long as the face
- nothing grows out of, passes through or melts into something else, and every edge can be followed from end to end
- straight things are straight, round things are round, and repeated parts such as window bars match
- each light has a visible source, and each shadow and reflection matches what casts it
- every object can be named at a glance, hangs or stands on something, and belongs in that place
- each piece of clothing, hair and jewellery has its approved colour in every picture of that person
- there is no writing, badge or logo that wasn't asked for
- each hand has five fingers, or the missing ones are plainly hidden, and it bends at a wrist
- each elbow bends the right way at waist height, and each arm leads to a shoulder
- the neck sits in the middle of the shoulders, ears are level with the eyes, and no eyebrow is drawn over hair
- each accessory is attached to something: the hair stick goes through the bun, glasses rest on the nose and reach the ear, a pendant hangs straight down from its cord
- shadows on the face, neck and clothes agree on one light, with no loose dark shapes, and no shoulder, arm or side of the body is dark on its own
- the hair has the same shape in every picture of that person, and no loose strand starts where the hairstyle would hold it
- sprites have no grey shine bands or white ticks on the hair, because the user reads them as AI
- the fringe covers brows and lashes, which never continue on top of the hair, and no iris is hidden
- each iris is a clean round shape with one small highlight, with no ragged white bites and no loose dots under the lashes
- hair behind a finger or an ear carries on at the other side, and no stray line crosses an ear

Anima runs on this PC through ComfyUI in `E:/ComfyUI`, with no quota, at about 30 seconds a picture. Start it in the background from `E:/ComfyUI/ComfyUI_windows_portable`:

`./python_embeded/python.exe -s ComfyUI/main.py --windows-standalone-build --listen 127.0.0.1 --port 8188 --disable-auto-launch`

Then write `jobs.json` in the batch folder and run `python art/generate.py art-inbox/batches/NAME`. Stop the server when you finish, because it holds most of the video memory.

- Write short lists of Danbooru tags. A paragraph describing Xia's face came back as a caricature and drowned out the style tags.
- Order the tags: `masterpiece, best quality, safe`, then `1girl, solo` or `no humans`, then the series and `type-moon, game cg`, then everything else. Never use `score_` tags.
- Keep the negative prompt short. Name only faults that have appeared.
- Xia: `adult, tall, slender, narrow waist, short hair, messy hair, bangs, hair between eyes, sidelocks, long eyelashes`. `mature female` with `soft lips, medium breasts` gave glossy skin that the user rejected as AI-looking. Her approved sprite and prompt are in `art-inbox/approved/xia/`, and Yue's are in `art-inbox/approved/yue/`. For a new pose, change only the pose and expression words in the approved prompt. Xia also needs `navy blazer, notched lapels`, or she gets a bomber jacket. Yue needs `buttoned cardigan, black buttons`. `belted` gives her a leather belt. Put an idle arm behind the back or in a pocket, because a hanging hand often breaks. Yue: `adult, slender`, because `mature female` makes her look sleepy.
- Supporting cast, approved: each person's picture and prompt are in `art-inbox/approved/NAME/`. For a new pose keep that prompt and change only the pose words, then match the clothes to the approved picture's colours. Add `muted colors`, or their clothes come out neon. Grandma needs `grandmother, elderly female, round face`, or she looks like an old man. Students need `university student, 20 years old`, or they look like children. Haoran needs `slim`, because `broad shoulders` makes him a bodybuilder. Paint Grandma's jade ring earrings by hand. `bent over` turns into a pin-up pose.
- Compose around its weak spots. One hand doing one simple thing is far safer than two hands sharing a cup.
- It can't count or spell. Lay real playing cards with `art/cards.py` and add writing afterwards.
- Keep a good picture that has a few faults. Paint roughly over each fault in the right colours, then run the whole picture as its own `guide` with strength 0.6, `until` 0.6, `change` 0.38 and the prompt that made it. This removed three rulers, rebuilt a picture frame and kept the face. A new seed loses the picture instead.
- Repair one small fault in an otherwise good picture with `python art/generate.py PICTURE.png --redraw LEFT TOP RIGHT BOTTOM --prompt "..."`, describing only that area. It saves three tries. This fixed eyebrows twice and failed on hands, so start again from a better drawing when a hand is wrong.
- Every redraw brings brow lines back over the fringe. Remove them last with `python art/generate.py PICTURE.png --comb X Y X Y ...`, and don't redraw after that.
- Characters, memories and backgrounds all use `tsukihime (remake)`.

## 4. Score

1. Open every return and work out which prompt it answers. Write `batch.json`: `{"images": [{"file": "returns/x.png", "kind": "sprite", "subject": "lin-xia"}]}`. Kinds are sprite, background and memory. Sprites need a subject, using the names in `art/review/anchors.json`. Give expressions drawn on the same body the same `"pose"` name so they are not marked down as a frozen pose.
2. Run `python art/review/slop.py sheet art-inbox/batches/NAME`. It mixes in known good and bad pictures under random numbers.
3. Look at each blind sheet, then open every `close-NN.jpg`, which enlarges one picture in six sections. In `review.json`, write under `checked` which objects you saw in each section and what you checked about them. Sprites and memories also list hands and wrists, elbows and shoulders, head and neck, eyes, hair against the approved sprite, accessories, clothes against the approved sprite, and light direction. `score` refuses blanks. Open every picture large and list its leftovers before you mark it. Never fill the notes from a template: 48 templated outfit notes passed while pockets, buttons and beauty marks were wrong. If you made the pictures, tell the user the score was not blind. Then give 0 (none) to 3 (severe) for each check, a note with the reason, and any faults. One fault means redo.
4. Run `python art/review/slop.py score art-inbox/batches/NAME`.

| Check | 3 means |
|---|---|
| stock_design, stock_place | Anyone typing one sentence would get this |
| neutral_posture | The body says nothing about the person |
| same_face | Swap the hair and it is another cast member |
| mechanical_line | Same weight and finish everywhere |
| flat_light | No clear source, or shadows that ignore it |
| no_focal_point | The eye has nowhere to land |
| set_dressing | Props that fill space and mean nothing |
| centred_product_shot | One object, centred, nothing happening |
| blank_props | Empty paper, signs or screens where content belongs |
| surface_filter | A medium such as hatching or watercolour laid evenly over ordinary digital art |

Faults force a redo whatever the score: `anatomy`, `proportions`, `broken_object`, `merged_objects`, `impossible_light`, `perspective`, `fake_text`, `off_model`, `wrong_colour`, `misplaced_accessory`, `patchy_shading`, `glossy_hair`, `contradicts_story`. `score` adds `patchy_shading` itself when a sprite has too many separate shadow shapes. It fails 8 of the 9 sprites the user rejected and passes all nine flat redraws.

Your marks set the score. Measurements can only make it worse, because the rejected ink test measured well and still looked generated. Under 20 is keep, 20 to 34 is fix with one targeted edit, and 35 or more is redo. The v2.5 baseline scored 67, with Yue's sprites at 39 and 44. The ink test scored 64 and the user rejected it. The measured part compares against a small set of visual novels with strong darks, so say so when a deliberately bright scene is marked down for it. Never raise a mark or a threshold to get a picture through.

## 5. Pick and install

Show the user the two or three best survivors for each image with their scores and main weakness. Nothing goes into the app until they choose. Their verdict beats the score. When they reject something you passed, add it to the bad list in `art/review/anchors.json` and work out which check missed it. After four failed tries, rewrite the brief instead of the wording.

`art/install_cast.py` installs the supporting cast and Xia, `art/install_scenes.py` the memories and every story background with tall versions cropped from the wide picture, and `art/install_yue.py` Yue's outfits with their blinks and mouth shapes, which `art-inbox/approved/face-scripts/yue_faces.py` draws first. All three read `art-inbox/approved/`. For anything they don't cover, cut out sprites, export WebP at the sizes used by `web/scripts/import-winter-art.mjs`, add the paths to the art index the reader uses, remove replaced files, and check the scene in the reader on desktop and phone sizes.
