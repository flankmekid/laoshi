# Art prompts and sounds for new shop items

The five looks, ten desk items, six wall items and six frames below are in the shop. This page has the prompts they were made with, and a list of free sounds that aren't used yet. Put finished pictures in `art-inbox/` with the file names given here.

A new item also needs a line in each of these:

- `catalog` in `api/app/services/rewards.py`, for its name and price
- `UserSettings` in `api/app/schemas.py`
- `web/src/lib/cosmetics.ts`
- for a look, `outfits` in `web/static/yue/v1/manifest.json`

## How to get usable pictures

- **Attach the reference every time.** Outfits are edits of the poses in `web/static/yue/v1/`. Without the reference her face drifts.
- **Ask for a flat magenta background.** The model paints a fake checkerboard when asked for transparency, and green would eat her eyes and jade. Magenta cuts out cleanly.
- **Her head must not move.** Blinking and lip movement are small patches pasted at fixed positions. If her face stays where it was, the patches we have still fit. If it shifts by a few pixels, every pose needs new ones.
- **Try one pose first.** Make `book` for a look, check it against the original, then do the rest as one sheet.

The twelve poses: `book`, `welcome`, `listen`, `explain`, `think`, `concern`, `laugh`, `proud`, `read`, `surprise`, `tease`, `wry`.

## Yue's looks

Hair comes with the outfit, because it's drawn into each pose. Each look is twelve pictures, named `<look>/<pose>.png`.

**Prompt for one picture.** Attach the pose and fill in LOOK from the table.

```text
Edit the attached picture of Yue. Change only her clothes and hairstyle, as described below.

Keep exactly as they are: her face, expression, eyes, round thin-framed glasses, beauty mark, skin tone, pose, hands, any object she holds, body proportions, the position and size of her head, the framing and the crop. Her face must line up with the original when the two pictures are laid over each other.

Style: match the original. Clean thin dark outlines, flat anime cel shading with one soft shadow tone, muted colours.

LOOK

Background: one flat, even magenta (#FF00FF) with no gradient, shadow, texture or glow. No magenta anywhere on her. Crisp edges. No text, no watermark. Portrait 3:4.
```

| Look | Price | LOOK |
| --- | ---: | --- |
| `rain` | 400 | Clothes: a mustard yellow raincoat, open over a grey knitted jumper and dark trousers. Hair: the same dark hair in one loose low braid over her shoulder, with a few damp strands at the front. |
| `winter` | 500 | Clothes: a long camel wool coat, a thick cinnabar red scarf and a cream jumper. Hair: the same dark hair, worn down to the shoulders and tucked into the scarf. |
| `festival` | 600 | Clothes: a modern Tang-style jacket in deep cinnabar with knotted buttons and a small plum blossom pattern, over a long black skirt. Hair: the same high bun, held by a gold plum blossom hairpin in place of the wooden one. |
| `hanfu` | 700 | Clothes: a Song dynasty style hanfu. A pale celadon long-sleeved beizi over a white top and a pleated ink-blue skirt. Hair: a soft low chignon with two loose strands and a single jade pin. |
| `weekend` | 400 | Clothes: an oversized navy sweatshirt with the sleeves pushed up, and straight jeans. Hair: a messy half-up bun with the rest of the hair down. |

### All twelve poses at once

Start a new chat for each look and attach two pictures:

1. `art-inbox/reference/glasses-all.png` for winter and weekend, or `no-glasses-all.png` for festival and hanfu.
2. The finished `art-inbox/<look>/book.png`.

```text
The first picture is a sheet with twelve poses of the same woman, in 4 columns and 3 rows. The second picture shows her in a new outfit and hairstyle.

Redraw the whole sheet with her wearing exactly the outfit and hairstyle from the second picture, in all twelve poses. Show the same fabric, colours, pattern, hair and hair accessories every time. Leave out the necklace, hairpin or hair clip from the first picture unless the second picture has it too.

Copy everything else from the first picture: the layout of 4 columns and 3 rows, each pose, the hands, any book she holds, and the size and position of every head. Each figure stays inside its own cell and runs off the bottom edge of that cell, as in the original. If she wears glasses in the first picture, keep them. If she doesn't, don't add them.

Each facial expression stays exactly the same, and they are all different. Look closely at these:
- Row 2, first: worried, not smiling. Eyebrows slanting up in the middle, mouth slightly open with the corners down, head lowered.
- Row 2, second: laughing with her eyes closed.
- Row 3, first: surprised, with a small round open mouth.

Her eyes are green in every pose.

Style: match the originals. Clean thin dark outlines, flat anime cel shading with one soft shadow tone, muted colours. Draw every face as carefully as in a single portrait.

Background: one flat, even magenta (#FF00FF) everywhere, with no lines, borders or gaps between the cells. No shadow, no glow, no text, no labels. Portrait 4:5, at the highest resolution you can make.
```

Save the download as `art-inbox/<look>/all.png`. It should be about 1800 x 2300. Then run:

```sh
python web/scripts/cut-art.py winter
```

If a few poses come out wrong, redo only those. A sheet of four or a single picture replaces the same pose from `all.png`.

### Four poses at a time

Use this if the faces in the big sheet look sloppy.

Three sheets finish a look.

Start a new chat for each look and attach two pictures. For sheets 2 and 3, stay in the chat, attach the next reference sheet and write `Now do the same for this sheet.`

1. The reference sheet from `art-inbox/reference/`. Use `glasses-1.png` to `glasses-3.png` for rain, winter and weekend, and `no-glasses-1.png` to `no-glasses-3.png` for festival and hanfu.
2. The finished `art-inbox/<look>/book.png`.

```text
The first picture is a sheet with four poses of the same woman in a 2 by 2 grid. The second picture shows her in a new outfit and hairstyle.

Redraw the whole sheet with her wearing exactly the outfit and hairstyle from the second picture, in all four poses. Show the same fabric, colours, pattern, hair and hair accessories every time. Leave out the necklace, hairpin or hair clip from the first picture unless the second picture has it too.

Copy everything else from the first picture: the 2 by 2 layout, each pose, each facial expression, the hands, any book she holds, and the size and position of every head. Each figure stays inside its own quarter and runs off the bottom edge of that quarter, as in the original. If she wears glasses in the first picture, keep them. If she doesn't, don't add them.

Style: match the originals. Clean thin dark outlines, flat anime cel shading with one soft shadow tone, muted colours.

Background: one flat, even magenta (#FF00FF) everywhere, with no lines, borders or gaps between the quarters. No shadow, no glow, no text, no labels. Portrait 3:4, at the highest resolution you can make.
```

For sheet 2, add this line to the prompt. The worried pose tends to come out smiling:

```text
Top left quarter: she is worried, not smiling. Her eyebrows slant up in the middle, her mouth is slightly open with the corners down, and her head is lowered and tilted as in the first picture.
```

Download the full-size picture, not the preview. It should be about 1500 x 2000 or larger. Save the sheets as `sheet-1.png`, `sheet-2.png` and `sheet-3.png` in `art-inbox/<look>/`, then run:

```sh
python web/scripts/cut-art.py rain
```

It cuts the poses out, moves each head to the right spot, and names any pose whose face doesn't match. Redo those on their own with the prompt above and save them as `<pose>.png` in the same folder. A single picture replaces the one in the sheet.

### Fixing a single picture

**If her head moves,** reply in the same chat:

```text
Her head moved. Redo it with her head, eyes and mouth in exactly the same pixel positions as the original I attached. Only the clothes and hair may change.
```

## Things for the desk

Start a new chat for each sheet and attach `web/static/yue/v1/study-landscape.jpg`, so the angle and light match.

**Sheet 1.** Save it as `art-inbox/desk/sheet-1.png`.

```text
Draw a sheet of four separate objects for the wooden desk in the attached room, in a grid of 2 columns and 2 rows. Each object is centred in its own square cell, fills about 65 percent of it, and has clear empty space on every side. Nothing touches or crosses into another cell.

Top row, left to right:
1. A small, thick wooden Go board with a few black and white stones on it, and one round wooden bowl of stones close beside it.
2. A round dark bamboo brush pot holding five calligraphy brushes with their tips up.

Bottom row, left to right:
3. A pale celadon gaiwan tea bowl with its lid on and a saucer under it.
4. A 1970s Chinese enamel thermos flask, red with painted white peonies.

Every object is seen as if it stood on the desk where the blue mug is: the same camera, looking slightly down at it, so the tops are visible. Draw all four from this same height and angle. Round bases are level ellipses. On anything with straight sides, the long front edge rises gently towards the right, like the front edge of the desk. It never slopes down to the right.

Style: match the room. Painted anime background art, thin dark outlines, muted colours, soft daylight from the left. All four clearly belong to one set.

Show only the objects. No desk, no room, no cast shadows, no reflections. Background: one flat, even magenta (#FF00FF) everywhere, with no lines, borders or gaps between the cells. No magenta, pink or purple on the objects. No text, no labels, no watermark. Square 1:1, at the highest resolution you can make.
```

**Sheet 2.** Save it as `art-inbox/desk/sheet-2.png`.

```text
Draw a sheet of four separate objects for the wooden desk in the attached room, in a grid of 2 columns and 2 rows. Each object is centred in its own square cell, fills about 65 percent of it, and has clear empty space on every side. Nothing touches or crosses into another cell.

Top row, left to right:
1. A small blue and white porcelain vase with one short branch of white plum blossom.
2. A small round bamboo steamer with four soup dumplings inside and its lid leaning against it. No steam.

Bottom row, left to right:
3. A traditional Chinese cloth tiger toy, yellow and red, sitting upright.
4. A shallow dark ceramic bowl with four ripe orange persimmons.

Every object is seen as if it stood on the desk where the blue mug is: the same camera, looking slightly down at it, so the tops are visible. Draw all four from this same height and angle. Round bases are level ellipses. On anything with straight sides, the long front edge rises gently towards the right, like the front edge of the desk. It never slopes down to the right.

Style: match the room. Painted anime background art, thin dark outlines, muted colours, soft daylight from the left. All four clearly belong to one set.

Show only the objects. No desk, no room, no cast shadows, no reflections. Background: one flat, even magenta (#FF00FF) everywhere, with no lines, borders or gaps between the cells. No magenta, pink or purple on the objects. No text, no labels, no watermark. Square 1:1, at the highest resolution you can make.
```

Then run `python web/scripts/cut-art.py desk`. It cuts the sheets up, adds a shadow where each item touches the desk, and names any item that runs over its cell.

**Fixing one item.** Reply in the same chat, and save the picture as `art-inbox/desk/<name>.png`. It replaces the one in the sheet.

```text
Redraw only the ITEM, alone and centred in a square picture on the same flat magenta. Same style and colours. Fix this: PROBLEM.
```

| Name | Item |
| --- | --- |
| `go` | Go board and a bowl of stones |
| `brushpot` | bamboo pot with five brushes |
| `gaiwan` | celadon gaiwan |
| `thermos` | red enamel thermos |
| `vase` | plum blossom in a porcelain vase |
| `steamer` | soup dumplings in a steamer |
| `tiger` | cloth tiger |
| `persimmons` | bowl of persimmons |
| `bonsai`, `goldfish` | made earlier, one at a time |

The mug is part of the room pictures. `cut-art.py mug` makes the patches in `web/static/yue/v1/clear/` that hide it while an item is on the desk. Run it again if a room picture changes.

## Things for the wall

All six fit in one sheet. Attach `web/static/yue/v1/study-landscape.jpg` and save the result as `art-inbox/wall/sheet-1.png`.

```text
Draw a sheet of six separate objects to hang on the plain back wall of the attached room, in a grid of 3 columns and 2 rows. Each object is centred in its own square cell, fills about 80 percent of the cell's height, and has clear empty space on every side. Nothing touches or crosses into another cell.

Top row, left to right:
1. A tall, narrow hanging scroll with a misty ink landscape of mountains and a river.
2. A tall, narrow hanging scroll of completely blank cream paper with a muted green silk border. Nothing is written or drawn on it.
3. A Beijing swallow kite in black, red and cream.

Bottom row, left to right:
4. A large red Chinese knot with a long tassel.
5. A round silk fan with a small bird painted on a branch, its handle pointing down.
6. Two small round red paper lanterns, one above the other on a single cord.

Every object is seen straight on and hangs perfectly upright, with no perspective.

Style: match the room. Painted anime background art, thin dark outlines, muted colours, soft daylight from the left. All six clearly belong to one set.

Show only the objects. No wall, no cast shadows. Background: one flat, even magenta (#FF00FF) everywhere, including through any gaps in an object, with no lines, borders or gaps between the cells. No magenta, pink or purple on the objects. No writing, no labels, no watermark. Landscape 3:2, at the highest resolution you can make.
```

Then run `python web/scripts/cut-art.py wall`. The names, in the same order, are `landscape`, `calligraphy`, `kite`, `knot`, `fan` and `lanterns`. The calligraphy scroll stays blank because picture models get strokes wrong. Its 静 was drawn on afterwards from the strokes in `hanzi-writer-data`, and the finished picture saved as `calligraphy.png`.

A flat-on object with straight sides, like the Go board, looks skewed against the desk. That one was slanted to follow the desk's edge and saved as `desk/go.png`.

## Books on the bookcase

Each vocabulary milestone puts one book on top of Yue's bookcase: 10, 50, 100, 250, 500 and 1,000 known words. They aren't in the shop. Until a book has a picture, the room stays as it is and the keepsake shows on the Progress page.

All six fit in one sheet. Attach `web/static/yue/v1/study-landscape.jpg` and save the result as `art-inbox/shelf/sheet-1.png`.

```text
Draw a sheet of six separate closed books for the top of the bookcase in the attached room, in a grid of 3 columns and 2 rows. Each book is centred in its own square cell, fills about 80 percent of the cell's width, and has clear empty space on every side. Nothing touches or crosses into another cell.

Every book lies flat on its back cover with its spine towards us, seen straight on from exactly the height of the spine, so only the spine and a very thin sliver of the cover are visible. The spine is a long, level, horizontal rectangle, about six times as wide as it is high. The top and bottom edges are perfectly straight and level, so the books can be stacked.

Top row, left to right:
1. A thin sewn Chinese booklet with a plain indigo paper cover and white stitching.
2. A slim cloth book in jade green with one narrow cream band.
3. A cloth book in cinnabar red with two thin gold lines.

Bottom row, left to right:
4. A thicker book in dark brown leather with raised bands.
5. A thick cream linen book with a faded plum blossom pattern.
6. A large traditional book case in deep blue brocade, closed with two small bone clasps.

Style: match the books already in the room. Painted anime background art, thin dark outlines, muted colours, soft daylight from the left. All six clearly belong to one set.

Show only the books. No shelf, no room, no cast shadows, no reflections. Background: one flat, even magenta (#FF00FF) everywhere, with no lines, borders or gaps between the cells. No magenta, pink or purple on the books. No writing on the spines, no labels, no watermark. Landscape 3:2, at the highest resolution you can make.
```

Then run `python web/scripts/cut-art.py shelf`. It saves the books in `web/static/yue/v1/shelf/` and lists them in `manifest.json`, which switches them on. To fix one book, save it alone as `art-inbox/shelf/<number>.png`, for example `250.png`, and run the command again. You can also start with one book and add the rest later.

## Profile frames

Rings around the round profile icon. All six fit in one picture, since they are shown small. Save it as `art-inbox/frame/sheet-1.png`. No reference picture is needed.

```text
Draw a sheet of six circular frames for small round profile pictures, in a grid of 3 columns and 2 rows. All six are the same size, each centred in its own square cell with clear space around it. They never touch.

Every frame is a perfect ring. The round opening in the middle is completely empty and exactly 70 percent of the ring's outer width. Small details may stick out slightly past the outer edge, but nothing reaches into the opening.

Top row, left to right:
1. Rolling auspicious clouds chasing each other around the ring.
2. A thin bamboo stem bent into a circle, with five leaves.
3. Two koi swimming nose to tail.

Bottom row, left to right:
4. A dark branch bent into a circle, with seven red plum blossoms.
5. A traditional Chinese window lattice.
6. The phases of the moon around the ring, with the full moon at the top.

Each frame has to read clearly at 48 pixels: few, bold shapes and at most three colours. Style: flat, like a paper cut or a woodblock print, all six clearly from one set. Colours: cinnabar red (#B23A26), ink black (#23241F), jade green (#2F6B57) and warm cream (#F3EADB).

Background: one flat, even magenta (#FF00FF) everywhere, including inside every opening. No grid lines, no shadow, no glow, no text, no labels. Landscape 3:2, at the highest resolution you can make.
```

Then run `python web/scripts/cut-art.py frame`.

| Name | Price | THEME |
| --- | ---: | --- |
| `clouds` | 50 | rolling auspicious clouds chasing each other around the ring |
| `bamboo` | 50 | a thin bamboo stem bent into a circle with five leaves |
| `koi` | 80 | two koi swimming nose to tail |
| `plum` | 80 | a dark branch with seven red plum blossoms |
| `lattice` | 60 | a traditional Chinese window lattice |
| `moon` | 80 | the phases of the moon, with a full moon at the top |

## Sounds

All are CC0, so they need no credit. Licences were checked on each listing on 20 December 2026. I haven't listened to any of them, so play them before choosing. Freesound downloads need a free account.

### Room sounds

Home makes its own wind and rain today. These would be sold as sets at 120–200 coins.

| Set | Recording | Length |
| --- | --- | ---: |
| Bamboo grove | [Birds, wind through bamboo and a stream, Japan](https://freesound.org/people/tomasloos/sounds/843520/) | 3:26 |
| Bamboo grove, spare | [Bamboo creaking in the wind](https://freesound.org/people/Yoyodaman234/sounds/667575/) | 2:03 |
| Summer night | [Crickets ambient noise, loopable](https://opengameart.org/content/crickets-ambient-noise-loopable) | 0:11 |
| Summer night, longer | [Night in the mountains, crickets](https://freesound.org/people/Brett+Butter/sounds/552157/) | 0:49 |
| Quiet café | [Osaka city centre café, calm](https://freesound.org/people/artsnbytes/sounds/785167/) | 4:23 |
| Night market | [Walking through a noisy food street](https://freesound.org/people/lastraindrop/sounds/720507/) | 8:47 |
| By the fire | [Sauna fireplace loop](https://freesound.org/people/HenKonen/sounds/797669/) | 2:02 |
| Wind chime | [Wind chime](https://freesound.org/people/Cigaro30/sounds/644684/) | 0:20 |

### Small sounds

| Moment | Recording | Length |
| --- | --- | ---: |
| Turning a page | [Turned page](https://freesound.org/people/MBPL/sounds/667180/) | 0:00.3 |
| Claiming coins | [Shuffling gold coins](https://freesound.org/people/The_Frisbee_of_Peace/sounds/575584/), cut to one second | 0:16 |
| Finishing a lesson | [Pouring tea into a glass](https://freesound.org/people/WilliamJMeyer/sounds/439587/), cut to two seconds | 0:21 |
| Buttons | [Interface Sounds by Kenney](https://kenney.nl/assets/interface-sounds) | pack |
