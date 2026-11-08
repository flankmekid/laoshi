from fastapi import APIRouter, Depends, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db import get_session
from app.models import Word
from app.templating import templates
from app.vocab import importer
from app.vocab import pinyin as py
from app.vocab.importer import HAN_RE

router = APIRouter()
PAGE_SIZE = 100


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_words(db: Session, q: str = "", level: int | None = None,
                 offset: int = 0, limit: int = PAGE_SIZE) -> tuple[list[Word], int]:
    stmt = select(Word)
    q = q.strip()
    if q:
        if HAN_RE.search(q):
            stmt = stmt.where(Word.hanzi.like(_like(q), escape="\\"))
        else:
            conds = [Word.english.ilike(_like(q), escape="\\")]
            plain = py.plain(q)
            if plain:
                conds.append(Word.pinyin_plain.like(_like(plain), escape="\\"))
            stmt = stmt.where(or_(*conds))
    if level:
        stmt = stmt.where(Word.hsk_level == level)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.options(joinedload(Word.card))
        .order_by(Word.hsk_level.is_(None), Word.hsk_level, Word.id)
        .offset(offset).limit(limit)
    ).all()
    return list(rows), total


@router.get("/words", response_class=HTMLResponse)
def words_page(request: Request, q: str = "", level: str = "", offset: int = 0,
               db: Session = Depends(get_session)):
    lvl = importer.parse_level(level)
    offset = max(0, offset)
    words, total = search_words(db, q, lvl, offset)
    ctx = {"words": words, "total": total, "q": q, "level": lvl, "offset": offset,
           "next_offset": offset + PAGE_SIZE if offset + PAGE_SIZE < total else None}
    if request.headers.get("HX-Request"):
        # "Load more" asks for rows only; the search box asks for the whole results block.
        name = "partials/word_rows.html" if offset else "partials/word_results.html"
        return templates.TemplateResponse(request, name, ctx)
    return templates.TemplateResponse(request, "words.html", ctx)


@router.get("/import", response_class=HTMLResponse)
def import_page(request: Request):
    return templates.TemplateResponse(request, "import.html", {"result": None})


@router.post("/import", response_class=HTMLResponse)
async def import_upload(request: Request, file: UploadFile, source: str = Form(""),
                        default_level: str = Form(""), db: Session = Depends(get_session)):
    data = await file.read(importer.MAX_BYTES + 1)
    label = source.strip() or (file.filename or "csv")
    result = importer.import_csv(db, data, source=label,
                                 default_level=importer.parse_level(default_level))
    status = 200 if result.added or result.duplicates else 422
    name = "partials/import_result.html" if request.headers.get("HX-Request") else "import.html"
    return templates.TemplateResponse(request, name, {"result": result}, status_code=status)
