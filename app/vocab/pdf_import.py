"""PDF word-list import with a vision model.

Each page is rendered to a JPEG on the homelab (pypdfium2) and sent to the LLM
(DeepSeek's deepseek-flash accepts images), which returns the vocabulary rows as
JSON. The rows then go through the same pipeline as CSV import.

Runs as a background job because a long PDF takes longer than one HTTP request
should (Cloudflare closes requests after 100 s). The page polls the job.
"""

import asyncio
import base64
import io
import json
import logging
import uuid
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError, field_validator

from app import db as dbmod
from app.llm.base import LLMProvider, LLMResponse
from app.tutor.contract import ContractError
from app.tutor.service import TutorError, _log_usage, ask_json
from app.vocab import importer

log = logging.getLogger("laoshi.pdf")

MAX_PAGES = 40
MAX_BYTES = 30 * 1024 * 1024
RENDER_SCALE = 2.0      # 144 dpi
MAX_EDGE = 1800         # px; enough for small print, keeps image tokens down

PDF_RULES = """\
You read one page of a Chinese vocabulary list (for example an HSK word list) from an image.
Extract every vocabulary entry on the page, in order. Copy the text as printed; do not invent \
entries, translate, or add words that are not on the page. Skip headers, page numbers and \
example sentences. If the page has no word list, return an empty list.
For each entry: hanzi (simplified Chinese, as printed), pinyin (as printed, empty if not \
printed), english (the meaning as printed; if only a Chinese explanation is printed, give a short \
English meaning), hsk_level (number if the page shows it, else empty).
Answer with one JSON object only, in this format:
{"words": [{"hanzi": "爱", "pinyin": "ài", "english": "to love", "hsk_level": "1"}]}
"""


class _PageWord(BaseModel):
    hanzi: str
    pinyin: str = ""
    english: str = ""
    hsk_level: str = ""

    @field_validator("hanzi", "pinyin", "english", "hsk_level", mode="before")
    @classmethod
    def _str(cls, v):
        return "" if v is None else str(v).strip()


class _Page(BaseModel):
    words: list[_PageWord] = []


def parse_page(text: str) -> list[dict[str, str]]:
    raw = (text or "").strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        raise ContractError("no JSON object found")
    try:
        page = _Page.model_validate(json.loads(raw[start:end + 1]))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ContractError(str(e).splitlines()[0]) from e
    return [w.model_dump() for w in page.words]


def render_pages(data: bytes, max_pages: int = MAX_PAGES) -> tuple[list[bytes], int]:
    """Return (JPEG bytes per page, total page count). Only the first max_pages are rendered."""
    import pypdfium2 as pdfium

    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as e:
        raise ValueError("Not a readable PDF file") from e
    try:
        total = len(pdf)
        images = []
        for i in range(min(total, max_pages)):
            page = pdf[i]
            img = page.render(scale=RENDER_SCALE).to_pil().convert("RGB")
            page.close()
            img.thumbnail((MAX_EDGE, MAX_EDGE))
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82)
            images.append(buf.getvalue())
        return images, total
    finally:
        pdf.close()


@dataclass
class PdfJob:
    id: str
    filename: str
    status: str = "running"   # running | done | error
    pages_total: int = 0
    pages_done: int = 0
    pages_failed: int = 0
    skipped_pages: int = 0    # beyond MAX_PAGES
    result: importer.ImportResult | None = None
    error: str = ""
    rows_found: int = 0
    task: asyncio.Task | None = field(default=None, repr=False)


JOBS: dict[str, PdfJob] = {}


def start_job(data: bytes, filename: str, *, llm: LLMProvider, source: str,
              default_level: int | None) -> PdfJob:
    job = PdfJob(id=uuid.uuid4().hex[:12], filename=filename)
    JOBS[job.id] = job
    job.task = asyncio.create_task(_run(job, data, llm, source, default_level))
    return job


async def _run(job: PdfJob, data: bytes, llm: LLMProvider, source: str,
               default_level: int | None) -> None:
    try:
        if len(data) > MAX_BYTES:
            raise ValueError("PDF is larger than 30 MB")
        images, total = await asyncio.to_thread(render_pages, data)
        job.pages_total = len(images)
        job.skipped_pages = total - len(images)
        model = getattr(llm, "vision_model", "") or None
        rows: list[dict[str, str]] = []
        for n, jpeg in enumerate(images, start=1):
            responses: list[LLMResponse] = []
            url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()
            messages = [
                {"role": "system", "content": PDF_RULES},
                {"role": "user", "content": [
                    {"type": "text", "text": f"Page {n} of {total}. Extract the vocabulary entries as JSON."},
                    {"type": "image_url", "image_url": {"url": url}},
                ]},
            ]
            try:
                page_rows = await ask_json(llm, messages, model, parse_page, responses)
                rows.extend(page_rows)
            except TutorError as e:
                job.pages_failed += 1
                log.warning("pdf %s page %d failed: %s", job.filename, n, e)
            with dbmod._SessionLocal() as s:
                _log_usage(s, responses, None, "pdf_import")
                s.commit()
            job.pages_done = n
        job.rows_found = len(rows)
        valid, errors = [], []
        for i, r in enumerate(rows, start=1):
            if not importer.HAN_RE.search(r["hanzi"]):
                errors.append(f"Entry {i}: '{r['hanzi']}' has no Chinese characters")
            elif not r["english"]:
                errors.append(f"Entry {i}: no English for {r['hanzi']}")
            else:
                valid.append(r)
        with dbmod._SessionLocal() as s:
            result = importer.import_rows(s, valid, source=source, default_level=default_level)
        result.errors = errors + result.errors
        if job.pages_failed:
            result.errors.insert(0, f"{job.pages_failed} page(s) could not be read")
        job.result = result
        job.status = "done"
        log.info("pdf %s: %d pages, %d entries, %d added", job.filename, job.pages_total,
                 job.rows_found, result.added)
    except Exception as e:  # noqa: BLE001
        job.status, job.error = "error", str(e)
        log.exception("pdf import failed")
