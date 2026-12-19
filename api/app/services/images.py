"""Make an uploaded photo safe to store and cheap to send."""

from __future__ import annotations

import io

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1280
MAX_PIXELS = 50_000_000


class ImageError(ValueError):
    pass


def prepare_image(data: bytes) -> tuple[bytes, int, int]:
    """Re-encode as JPEG, which also drops location and other metadata."""
    try:
        with Image.open(io.BytesIO(data)) as opened:
            if opened.width * opened.height > MAX_PIXELS:
                raise ImageError("this image has too many pixels")
            image = ImageOps.exif_transpose(opened).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as e:
        raise ImageError("this file is not a readable image") from e
    image.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=85)
    return out.getvalue(), image.width, image.height
