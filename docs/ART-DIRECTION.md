# Art direction · Hangzhou

For both apartment and object work, first read [the shared style guide](../art/style/STYLE.md), [the measured palette](../art/style/palette.json) and [the Blender materials](../art/blender/style.py). Use camera D for rooms, including when older skill examples mention C. These files define the current palette and finish.

Keep the existing study’s warmth and legibility. Use docs/yue-study.png, docs/yue-environments.jpg and web/static/yue/v1/manifest.json as continuity references. Preserve the existing twelve Yue poses and alignment for facial overlays. A Blender room is a separate interactive view. Its composition can guide a full-screen illustrated scene.

## Cameras

| Preset | Composition | Tradeoff |
|---|---|---|
| A | Orthographic from the front right at 35.26° elevation, right wall removed | Clear corner depth, smaller furniture at phone width |
| B | Orthographic front at 0° | Strong elevation silhouettes, overlapping floor items |
| C | Orthographic front around 30° | Tabletop and floor stay visible. Legacy comparison. |
| D | Low corner view, 34° off front and 14° above horizontal | Default. Keep the two-wall silhouette and a clear view of the desk. |
| V | Level perspective at 16:9, matched to study-landscape.jpg | Scene backgrounds. No cutaway edge, and nothing in front of the camera can be shown. |
| P | Level perspective at 9:16, matched to study-portrait.jpg | Portrait scene backgrounds. Staged on its own, never a crop of V. |

Use the same framing for all layers in a room variant. Review at 360 px wide before committing. A transparent edge should stay clean on dark and light backgrounds. Keep a margin around the silhouette. The room should read as the shipped study seen from another angle: overcast daylight through a charcoal window, cloudy warm grey plaster, walnut with real grain, muted textiles and a faint drawn contour. Keep highlights to window, porcelain and lamp. Outside is a hazy plane tree and tiled roofs, built as geometry. Night stays blue and readable, with one warm pool where someone would work. Leave a large part of the wall empty so a character can stand against it. [STYLE.md](../art/style/STYLE.md) has the measurements.

## Set dressings

The player starts with a compact one-room studio, a single bed and a desk. Reserve a room identifier so a later expansion can add a balcony or second room. Grandma’s tea set in the test scene is a scale preview only. Start with an empty slot in the shipped game. Yue’s study follows the in-app landscape. Place the writing desk, blue mug, notebook and chair below a black-framed window on the left wall. Keep the low walnut bookcase on the right and leave the middle open for Yue. Let her move objects between chapters and occasionally ask for advice. The player owns only their studio inventory.

| Object | Tap | Small reaction |
|---|---|---|
| Desk | Resume study | Lamp brightens |
| Books | Open reading library | One spine moves forward |
| Bed or lamp | Toggle lighting | Short crossfade |
| Tea set | Open gift memory and vocabulary | A single wisp of steam |
| Plant | Tend plant | Leaves settle |
| Record player | Change music | Disc turns only during playback |

Use a separate edit button to change compatible items. Source furniture from learning coins, friendship gifts, chapter rewards, achievements and seasonal events. Keep a list alternative to tapping objects. Prevent input during transitions from firing a second action. Reduced motion skips effects. Ensure keyboard operation, labelled controls and roughly 44 px touch targets.

## Map and navigation

Start with a Blender blockout, then illustrate over it. Represent relative neighborhoods without promising navigation accuracy. West Lake anchors the composition. Reserve distinct readable shapes for the studio, Yue’s apartment, campus, teahouse, café, Grandma’s house, park and music venue. Export a clean plate plus normalized anchors and masks. Keep labels and portraits in UI.

The map replaces a separate path screen. Put the path beside it on desktop and in a draggable bottom sheet on mobile. Collapsed shows current progress, half shows objectives and events, expanded shows the branch. Provide tap controls for every sheet position. Unknown places and chapters show only ?. Use a book for main events, portrait for character arcs, leaf for short encounters and heart for opted-in dates. Highlight available portraits. Never rely on color alone. Bound map panning within its panel and keep controls inside safe areas.

## Narrative art and sound

Launch with the existing study plus teahouse, lakeside park, coffee shop, Grandma’s house and jazz bar. Produce highlighted exchanges as separate illustrations. Produce seven supporting identities across all packs. Grandma, Lin Xia and Camille are fixed. Chen Yu and Chen Yutong share the musician role. Lin Haoran and Xu Ning share the volunteer role. Load only the five supporting identities in the saved cast. Draw six reusable expressions per identity for 42 supporting sprites in total and 30 per playthrough, excluding Yue. Use neutral, delighted, amused, surprised, concerned and annoyed. Give each variant a distinctive silhouette, clothing, personal props, voice and portrait. Check group illustrations, phone photos and seasonal outfits for both mixed combinations as well as both same-gender combinations. Lock eye line, feet, pivot and scale. Leave room for English subtitles and pinyin. Check framing in portrait and landscape. Give each character a distinct Mandarin voice with reviewed pronunciation and subtitles. Duck ambience during speech.

Reuse current reward IDs weekend, rain, festival and hanfu. First show a look in its chapter, grant it once afterwards, then restore the learner’s equipped outfit. Preserve previously purchased rights. Follow docs/cosmetics-art.md for pose production. Never put text directly into background art.

## Commissioning brief

For a new environment supply season, time of day, camera plate, focal object, character standing positions and reserved dialogue area. For props supply dimensions, contact plane, shape language, color swatches, interaction and a scale reference. Store original creator, URL, license version, use permissions, credit and modifications for each external model or texture. Prefer procedural assets. Keep uncertain material out of released packs.
