"""Draw the install icons from Yue's portrait. Needs Pillow.

    python web/scripts/make-icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

STATIC = Path(__file__).resolve().parents[1] / "static"
PAPER, CINNABAR = "#f3eadb", "#b23a26"
SIZE = 1024


def icon(scale: float) -> Image.Image:
    """`scale` shrinks the drawing for masks that cut the corners off."""
    portrait = Image.open(STATIC / "yue/v1/proud.png").convert("RGBA")
    # The cut-out keeps faint smudges around the figure, which show on a flat colour.
    portrait.putalpha(portrait.getchannel("A").point(lambda a: max(0, min(255, (a - 110) * 2))))
    head = portrait.crop((172, 0, 592, 420))
    side = round(SIZE * scale)
    head = head.resize((side, side), Image.Resampling.LANCZOS)
    image = Image.new("RGB", (SIZE, SIZE), PAPER)
    radius = round(SIZE * 0.41 * scale)
    middle = (SIZE // 2, round(SIZE * (1 - 0.52 * scale)))
    ImageDraw.Draw(image).circle(middle, radius, fill=CINNABAR)
    image.paste(head, ((SIZE - side) // 2, SIZE - side), head)
    return image


for name, scale, sizes in (("yue", 0.97, (192, 512)), ("yue-maskable", 0.8, (512,))):
    for size in sizes:
        icon(scale).resize((size, size), Image.Resampling.LANCZOS).save(
            STATIC / f"icons/{name}-{size}.png", optimize=True
        )
