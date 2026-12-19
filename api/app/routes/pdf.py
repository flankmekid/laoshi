import base64
import logging

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from psycopg import AsyncConnection

from app.auth import AuthUser
from app.db import get_conn
from app.deps import current_user, require_vision
from app.schemas import ExtractedWords
from app.services.pdf import PdfError, render_pdf_pages
from app.services.prompts import mode_pdf_ingest
from app.services.usage import BudgetExceeded, PriceUnknown

router = APIRouter(prefix="/api")
log = logging.getLogger("laoshi.pdf")

MAX_PDF_BYTES = 20 * 1024 * 1024
MAX_PAGES = 3
MAX_WORDS = 80


@router.post("/pdf/extract")
async def extract_pdf(
    request: Request,
    file: UploadFile = File(...),
    user: AuthUser = Depends(current_user),
    conn: AsyncConnection = Depends(get_conn),
) -> dict:
    vision = require_vision(request)
    data = await file.read(MAX_PDF_BYTES + 1)
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF is larger than 20 MB")
    try:
        pages = render_pdf_pages(data, max_pages=MAX_PAGES)
    except PdfError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    words: dict[str, dict] = {}
    for page_number, png in enumerate(pages, start=1):
        messages = [
            {"role": "system", "content": mode_pdf_ingest()},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Extract the vocabulary from this page."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:image/png;base64,"
                            + base64.b64encode(png).decode("ascii")
                        },
                    },
                ],
            },
        ]
        try:
            extracted: ExtractedWords = await vision.complete_json(
                messages, ExtractedWords, temperature=0.1, max_tokens=1500
            )
        except (BudgetExceeded, PriceUnknown):
            raise
        except Exception as e:  # noqa: BLE001
            log.exception("Qwen extraction failed on page %s", page_number)
            raise HTTPException(
                status_code=502,
                detail=f"vision extraction failed on page {page_number}",
            ) from e
        for word in extracted.words:
            hanzi = word.hanzi.strip()
            if hanzi and hanzi not in words:
                words[hanzi] = {
                    "hanzi": hanzi,
                    "pinyin": word.pinyin.strip(),
                    "english": word.english.strip(),
                }

    items = list(words.values())[:MAX_WORDS]
    if items:
        cur = await conn.execute(
            "select distinct on (hanzi) id, hanzi, pinyin, meanings, hsk_band "
            "from public.words where hanzi = any(%s) "
            "order by hanzi, (hsk_band is null), hsk_band nulls last, id",
            ([item["hanzi"] for item in items],),
        )
        known_words = {row["hanzi"]: row for row in await cur.fetchall()}
    else:
        known_words = {}

    result = []
    for item in items:
        existing = known_words.get(item["hanzi"])
        if existing:
            result.append(
                {
                    "hanzi": existing["hanzi"],
                    "pinyin": existing["pinyin"],
                    "english": item["english"]
                    or "; ".join((existing.get("meanings") or [])[:2]),
                    "meanings": existing.get("meanings") or [],
                    "word_id": existing["id"],
                    "in_dictionary": True,
                }
            )
        else:
            result.append(
                {
                    "hanzi": item["hanzi"],
                    "pinyin": item["pinyin"],
                    "english": item["english"],
                    "meanings": [item["english"]] if item["english"] else [],
                    "word_id": None,
                    "in_dictionary": False,
                }
            )
    return {"pages_processed": len(pages), "words": result}
