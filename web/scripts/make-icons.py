"""Draw the install icons from Yue's approved portrait. Needs Pillow.

    python web/scripts/make-icons.py
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
PAPER, CINNABAR = "#f3eadb", "#b23a26"
SIZE = 1024
# The middle of the crop in the portrait, and how wide it is at full scale.
X, Y, WIDTH = 440, 205, 500


def icon(scale: float) -> Image.Image:
    """`scale` shrinks the drawing for masks that cut the corners off."""
    portrait = Image.open(ROOT / "art-inbox/approved/yue/calligraphy/proud.png").convert("RGBA")
    half = round(WIDTH / scale / 2)
    head = portrait.crop((X - half, Y - half, X + half, Y + half)).resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    image = Image.new("RGB", (SIZE, SIZE), PAPER)
    ImageDraw.Draw(image).circle((SIZE // 2, SIZE // 2 + round(8 * scale)), round(420 * scale), fill=CINNABAR)
    image.paste(head, (0, 0), head)
    return image


for name, scale, sizes in (("yue", 1, (192, 512)), ("yue-maskable", 0.84, (512,))):
    for size in sizes:
        icon(scale).resize((size, size), Image.Resampling.LANCZOS).save(
            ROOT / f"web/static/icons/{name}-{size}.png", optimize=True
        )
