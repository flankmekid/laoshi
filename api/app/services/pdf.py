"""Render PDF pages to PNG for the Qwen vision extraction."""

from __future__ import annotations

import io


class PdfError(ValueError):
    pass


def render_pdf_pages(data: bytes, *, max_pages: int = 3, max_side: int = 1600) -> list[bytes]:
    if not data:
        raise PdfError("empty file")
    if not data.startswith(b"%PDF"):
        raise PdfError("not a PDF file")
    try:
        import pypdfium2 as pdfium
        from PIL import Image
    except Exception as e:  # pragma: no cover - dependencies are installed in the image
        raise PdfError(f"PDF support is unavailable: {e}") from e

    try:
        document = pdfium.PdfDocument(data)
    except Exception as e:
        raise PdfError(f"could not read the PDF: {e}") from e
    try:
        page_count = len(document)
        if page_count == 0:
            raise PdfError("the PDF has no pages")
        images: list[bytes] = []
        for index in range(min(page_count, max_pages)):
            try:
                page = document[index]
                bitmap = page.render(scale=2.0)
                image = bitmap.to_pil().convert("RGB")
                image.thumbnail((max_side, max_side))
                buffer = io.BytesIO()
                image.save(buffer, format="PNG", optimize=True)
                images.append(buffer.getvalue())
            except Exception as e:
                raise PdfError(f"could not render page {index + 1}: {e}") from e
        return images
    finally:
        try:
            document.close()
        except Exception:  # pragma: no cover
            pass
