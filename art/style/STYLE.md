# Laoshi studio style · v2

Use this for both laoshi-room and laoshi-object. The target is `web/static/yue/v1/study-landscape.jpg`: a real room, drawn. Surfaces are physically believable, light is soft and overcast, colour is muted, and contours carry a faint drawn line. An asset is finished when it could sit in that painting without looking like a toy or a product shot.

v1 (`art/blender/v1`) is kept only for comparison. It failed because books were 8 cm thick, every edge had the same fat bevel, light came from nowhere and the view was a photo stuck on the wall. Check new work for those four faults first.

## Choose a reference before modelling

Inspect the closest shipped scene and prop in web/static/yue/v1 and name what you are borrowing. Use the user's newest image for form and placement, then translate it to this palette and finish.

| Decision | Reference | What carries across |
|---|---|---|
| Room proportions and light | study-landscape.jpg, study-portrait.jpg | Charcoal window set in a plaster recess, flat grey daylight, walnut, long empty wall |
| Night | study-rain-landscape.jpg | Blue-grey room that stays readable, one amber pool on the work surface, lit windows outside |
| Ceramics | desk/gaiwan.webp, desk/vase.webp | Flared lip, foot ring, pale rims and darker glaze where it pools |
| Natural forms | desk/bonsai.webp, desk/persimmons.webp | Asymmetry, varied leaf size, visible stems |
| Crafted objects | desk/brushpot.webp, desk/go.webp, desk/steamer.webp | Real joints, narrow timber edges |
| Keepsakes | desk/goldfish.webp, desk/tiger.webp, desk/thermos.webp | One readable gesture, one main hue |
| Hanging pieces | wall/ | Distinct outline, ivory paper, thin cords, no baked UI text |
| Character contrast | book.png, welcome.png | A light, quiet wall behind the face and dark hair |

Outfit families are accent references: Festival deep red, Hanfu pale celadon, Moonlight charcoal and parchment, Rain ochre, Weekend blue-grey, Winter tan. Use one family per composition.

## Geometry

- Work at real dimensions. A book is 2 to 4.5 cm thick, a floorboard 9 cm wide, a tabletop 3.5 cm thick, a cup 6 cm tall.
- Ease timber edges by 1 to 3 mm. A bevel you can see from across the room is too big.
- Build things the way they are made: posts, rails, aprons, drawer fronts with shadow gaps, glued-up staves, slats, plinths. Bent parts are one continuous `sweep`.
- Turned and thrown pieces use `lathe` with a real wall thickness, foot ring and lip. Spouts and cups are hollow.
- Upholstery uses `cushion` with piping. Bedding uses `drape`, a cloth simulation over the actual mattress and frame.
- Plants have stems, stalks and leaves that bend under their own weight. Young leaves are smaller and paler.
- Vary repeated items in families, not one by one. Real shelves hold runs of similar books, with an occasional gap or lean.
- Never stand in for a form with a rounded cube or a stretched sphere.

## Materials

Ask for them by name with `mat("walnut")`, or pass the name to a geometry helper. A hex value takes a finish, such as `("#4a5d76", "cover")`.

| Surface | Lit target by day | Names |
|---|---|---|
| Rear plaster | #a69b98 | plaster. Cloudy trowel marks, fine grain, no sheen |
| Floor | #7c6153 | plank. Separate boards, tone varies by board, soft reflections |
| Desk and shelves | #947e77 in glare, #4f382c in shade | walnut, endgrain for trim and shadowed backs |
| Window frames | #363637 | ink |
| Cut wall and slab | neutral, darker than the plaster | cut |
| Mug, gifts | #566270, gaiwan.webp | mug, celadon, porcelain |
| Fabrics | hanfu and weekend families | linen, sage, silk, slate, navy, rust, jute |
| Metal, stone, clay | | brass, steel, stone, terracotta |
| Paper, books, leaves | #d9d2cd | paper, pages, leaf, leaf_light, leaf_dark |

- UVs are in metres and grain follows the long side of each board. Keep both true in custom meshes by using `Builder`.
- Image maps in art/textures supply luminance and relief only. Colour always comes from the palette.
- The swatches in style.py are albedo, so they are more saturated than the lit targets. Judge the render, not the swatch.
- Wear belongs where hands and feet go. `Graph.edges` breaks it into patches. Never outline a whole object with it.
- Keep pure white, pitch black, mirror gloss and saturated primaries out of ordinary objects. Jade, cinnabar and brass are for a seal, a clasp or a lid.

## Light

- `light.room(opening)` is the only room lighting. Day comes through the window and bounces around a closed room. The ceiling and near walls exist but are hidden from the camera.
- Day is overcast, with a barely visible sun. Do not add a key light to make an object stand out.
- Night stays readable. Blue from the window, a dim grey fill, and warm light from a lamp or `light.pool`. The warm light should reach the floor and the nearest walls, not only the desk.
- `light.still_life()` runs automatically for standalone objects and keeps a soft contact shadow in the alpha.
- Linework is added after rendering, about one pixel wide. It should be felt more than seen.

## Outdoors

`outdoors.py` builds a small stage set of plane tree, tiled roofs, hedges, hazy trees and sky. It is real geometry, lit with the scene, and shows only through the opening. Never put a photo or painting on the window.

## Staging

- Camera D is orthographic, 14° up and 34° off front. It is the default for the interactive apartment.
- Camera V is the painting's own perspective at 16:9. Use it for scene backgrounds and for judging a left-window room against the reference.
- Leave a clear standing place for a character and keep one large area of wall empty. In Yue's study that is the middle of the back wall.
- Put each swappable piece in its own section. Do not decorate around an empty slot.

## Deliverable check

1. Render in context at 1920 px and look at it next to the reference. Then crop into the hardest area.
2. Look for floating or sunken contacts, parts that pass through each other, texture that repeats, reflections that veil the window, and near-black corners.
3. View it at phone width, and against both #f3eadb and #18140f.
4. For rooms with the study layout, compare sampled colours from view V with palette.json.
5. Record references, material names and deliberate deviations. Output manifests carry the style ID laoshi-study-v2.
