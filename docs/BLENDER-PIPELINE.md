# Laoshi · Headless Blender workshop

Tested locally with Blender 5.3.1 on Windows. The authoring agent interprets the reference and writes a procedural recipe. Blender generates geometry and renders it. A reference image alone does not automatically reconstruct a mesh. The outputs are editable proofs, separate from the released game.

## Shared style

Read art/style/STYLE.md before every recipe. Both skills use the same toolkit through build.py. The low corner D camera supersedes older C examples. The source of truth for released artwork is web/static/yue/v1. To inspect an updated palette, run api/.venv/Scripts/python art/style/audit.py from PowerShell. It prints JSON and requires Pillow. Compare with art/style/palette.json before accepting any new measurements. Preserve material roles if a change in frequency reorders a family. UI tokens, fixed study regions and representative opaque colors serve different purposes.

## Getting started

Run from the repository root with Python 3 and Blender. Set BLENDER_BIN to the executable if Blender is outside PATH. The launcher also recognizes the local Steam install.

```powershell
$env:BLENDER_BIN = 'E:\SteamLibrary\steamapps\common\Blender\blender.exe'
python art/install_skills.py
python art/textures/fetch.py
python art/blender/run.py player --view D --size 960
python art/blender/run.py yue --night
python art/blender/run.py yue --view V --size 1920 --samples 512
python art/blender/run.py desk
python art/blender/run.py plant
python art/blender/run.py tea
python art/blender/check.py
```

Canonical instructions live in art/skills/laoshi-room/SKILL.md and art/skills/laoshi-object/SKILL.md. The installer copies them to .claude/skills for Claude Code and .agents/skills for Codex and Antigravity. Pass claude or agents to select just one destination. Existing different files stop the copy for review. Restart the client or start a fresh workspace session after installation. If automatic discovery is unavailable, ask the agent to read the canonical file directly.

- [Codex project skills](https://developers.openai.com/codex/skills/)
- [Claude Code project skills](https://code.claude.com/docs/en/skills)
- [Antigravity workspace skills](https://antigravity.google/docs/skills/)

Example room request: “Use laoshi-room with this screenshot. Keep the back window, the honey floor and the sage duvet. Start from player, add a folding screen behind the plant and produce a separate studio_v2 recipe in camera D. Show me daylight and evening.”

Example object request: “Use laoshi-object to model the celadon pot in this photo. Fit a 30 cm shelf. Preserve the crackle pattern and foot ring. Show me the thumbnail and in-room scale.” If only a description is available, document inferred measurements before building.

## Toolkit

build.py loads `recipes/ID.py` with every helper below already in scope.

| File | Holds |
|---|---|
| stage.py | Options, `section`, `place`, cameras, GPU choice, layers, linework, output |
| style.py | Named materials, `mat`, and `Graph` for writing new ones |
| geo.py | `box`, `lathe`, `sweep`, `tube`, `curve`, `cushion`, `drape`, `moulding`, `panel`, `Builder` |
| rooms.py | `shell`, plus the `LEFT`, `RIGHT`, `FRONT`, `BACK` and `HEIGHT` of the room |
| light.py | `light.room`, `light.pool`, `light.still_life` |
| outdoors.py | The view through the window, built by `shell` |
| furniture.py | `writing_desk`, `side_chair`, `stool`, `bookcase`, `single_bed` |
| props.py | Books, mug, notebook, plant, rug, lamp, scroll, vase and tea set |
| v1/ | The first toolkit, frozen so old and new can be rendered side by side. Never extend it |

`art/blender/v1/build.py` takes the old recipes. `run.py` always uses the current toolkit.

## Textures

`art/textures/sources.json` is the attribution manifest. It records title, creators, page, license, modifications, real width and checksum for every map. The images are ignored by Git, so run `python art/textures/fetch.py` once after cloning. It downloads what is missing and rejects a file whose checksum differs. `fetch.py --add ID` records another Poly Haven texture, all of which are CC0. A source with any other license needs its own entry and a review before it is used.

## Generated assets

Each build writes art/renders/ID-VIEW-TIME-LAYER with scene.blend, preview.png and manifest.json. These directories are ignored by Git. Rebuilding the same variant replaces generated outputs. Preserve hand edits elsewhere. Never use generated folders as the only copy of custom work. The recipes, the texture manifest and Blender are enough to rebuild everything.

```powershell
python art/blender/run.py player --view A
python art/blender/run.py player --size 960 --layer shell
python art/blender/run.py player --size 960 --layer tea
python art/blender/run.py book_stack --size 384
python art/blender/check.py player-D-day-full player-D-day-shell player-D-day-tea
```

Cameras are defined in ART-DIRECTION.md. The default is D at 800 px and 64 samples, which is enough to judge composition. Final renders use `--size 1920 --samples 512`. View V is 16:9 and `--size` is its width. Cycles uses the first GPU it finds through OptiX, CUDA, HIP, Metal or oneAPI and otherwise the CPU. The manifest records which one was used.

Regenerate full and layer variants at matching size, samples and view. The standalone object camera fits the object. The layer camera fits the complete room.

### Layers

A layer contains one slot, lit as it is in the room, plus the shadow it casts. The shadow is measured: the receiving surfaces are rendered with and without the piece, and the ratio goes into the alpha. Stack layers with ordinary alpha blending, shell first and then in section order.

- `section(..., on="desk")` names the piece that receives the shadow. The default is the shell.
- A layer is not cut by furniture standing in front of it, so order matters. Occlusion masks for moving characters still need authoring.
- Shadows between two pieces on the same host are not recorded, nor is the light a piece bounces onto its neighbours.
- A layer needs three renders and a line pass. Use 960 px until the layout is settled.

Slots in the manifest include world anchor, normalized top-left UV, depth from the camera, optional action and mesh count.

## Production batches

A release renders into its own batch so final proofs in art/renders are never touched. `python art/blender/run.py ASSET --batch v2.4 --variant NAME` writes a one-off proof to art/production/v2.4/proofs. Releases use the batch driver instead:

```powershell
python art/production/produce.py plan              # every job, current or pending
python art/production/produce.py render --proof    # 640 px, 48 samples, separate folder
python art/production/produce.py render            # 1920 px, 512 samples, resumes
python art/production/produce.py validate          # stacks every layer set against its full render
python art/production/produce.py export            # WebP, crops, hit polygons, manifest
python art/production/queue.py                     # image-generation requests with their references
python art/production/produce.py report            # HANDOFF.md
```

A job is current when its record carries the hash of the recipe, the toolkit, the settings and the job itself. One Blender process renders a whole group, so a scene and its cloth simulation are built once per lighting state.

- `--set key=value` passes a choice to the recipe, read as `choices["key"]`, for example `--set shot=close`.
- `look_from(view, eye, lens, shift_x, shift_y, yaw)` gives a recipe its own V or P camera. P is 1080 × 1920 and staged separately, never cropped from V.
- `framed_by.append("shell")` pins camera D to the room, so every layer of every placement shares one canvas.
- Lights belong to the section that creates them. Objects marked `lit`, such as a lamp shade, stay in place to shape the light while their section is hidden. `shoot(..., glow=...)` chooses which sections' lights are on.
- `stage.shadowed` measures a layer's shadow against the sections drawn before it, with those cut out. Stacked in order, the shadows multiply back to the full render.
- A job with `tint: True` keeps the colour of the change it makes to the receivers, not only its darkness, so a glossy floor keeps the reflection and warm bounce of an optional piece. Optional pieces use it; starter pieces keep the grey shadow.
- `python art/production/produce.py restamp "GLOB"` carries finished finals across a toolkit change. It re-renders their proofs and keeps a final only if its job is unchanged and the new proof is within 2/255 of the old one. Everything else is left pending for `render`.
- `python art/production/produce.py audit` decodes the exported WebP files, compares them with the lossless masters, builds desktop and mobile comparison sheets, and measures download size and decoded GPU memory for typical room states.

### Experimental batch

`--batch experimental` runs the same commands on art/production/experimental.py, with outputs in art/production/experimental. It holds work that is not part of the approved release: the furniture catalogue (art/blender/extra/catalog.py and catalog.json), atmospheres for both apartments (extra/weather.py, chosen with `--set atmosphere=NAME`), animation masks and anchors, and the story reference sets (recipes env_*.py with extra/env.py). Its source hash follows each recipe's own dependencies, so changing one story set leaves the others current.

- Code in art/blender/extra is outside the release source hash, so experiments never invalidate release outputs.
- `extra.refs.install()` adds two mask kinds for reference sets: `depth=True` writes 16-bit inverse depth normalised between the 1st and 99.5th percentiles, and `segments=[...]` writes flat colours per object group with the legend in the record.
- Story reference sets are rendered with `--proof` only. They are composition plates for painted backgrounds, not runtime art.
- Sweeps along Z need `up=(1, 0, 0)`; with the default up vector a vertical tube has no width.

## New recipes

Use a unique Python identifier as the filename in art/blender/recipes. The launcher runs that trusted local file in the toolkit namespace. Inspect code before execution. Never use downloaded scripts as recipes. Copy book_stack.py for an object and player.py for a room.

```python
def reading_corner():
    section("shell")
    opening = shell("back", centre=0, width=1.96, low=1.0, high=2.58)
    light.room(opening)

    section("books", (1.2, 1.49, 0), "library")
    with place(1.2, 1.49, 0):
        inner, bays = bookcase(1.4, .32, 1.1)
        for row, (z, clear) in enumerate(bays):
            shelf_of_books(-inner / 2, inner / 2, -.125, z, clear, ("corner", row))


builders["reading_corner"] = reading_corner
```

- Work in metres, Z up, X right, positive Y toward the back wall. The room is 4.34 by 3.4 m and 2.9 m high.
- Furniture and props build around their own origin at the base centre. Position them with `place(x, y, z, turn, scale)`, which can be nested.
- `box` takes a centre and a size. `lathe` takes (radius, height) points. `sweep` takes a path with widths and heights that may vary along it.
- Seed random variation with `rng("name", n)` so a rebuild gives the same piece.
- Define shared geometry once in furniture.py or props.py, then use it in both the standalone and the host recipe.
- Mark scenery and blockers with `backstage` so they stay out of framing and mesh counts.

If a complex prop needs imported geometry, validate its rights, normalize dimensions and remove embedded dependencies before inclusion.

## Non-destructive editing

For an existing scene, inspect object names before writing a small trusted edit. edit.py supplies bpy and scene. It opens no templates, requires a new output name and saves a copy. Do not use recipes that save over the input. The following example changes area light power in a generated room.

```powershell
& $env:BLENDER_BIN -b --factory-startup --disable-autoexec art/renders/player-D-day-full/scene.blend --python-exit-code 1 --python art/blender/edit.py -- art/blender/recipes/light_test.py art/renders/player-D-day-full/review-copy.blend
```

Reopen the copy with factory startup and autoexec disabled, render to a fresh path, and compare the source hash. Keep the original file and its external textures. Changes made to a copy do not automatically update procedural recipes or the old manifest.

## Acceptance

1. Run check.py on the named outputs. It checks PNG type and dimensions, saved scene presence, normalized anchors, populated slots and full/layer framing. It does not judge visual quality.
2. Open each preview on a contrasting background. Verify floor contact, clear opening silhouettes, original proportions and a useful camera at mobile size. Inspect joins, transparent edges and day/night differences. For layers, stack the set and compare it with the full render. Reject stray geometry or missing textures.
3. For final delivery add licensed source metadata, interaction bounds, occlusion ordering, thumbnail, localized name and slot compatibility. Confirm the full-size and mobile exports in the app before replacing art. The current tool does not publish to the game.
4. If the OS thumbnail cache is unwritable, check the actual PNG and .blend independently. Use factory startup to avoid dependencies on user add-ons.
