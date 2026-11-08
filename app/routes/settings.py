from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import settings_store
from app.db import get_session
from app.templating import templates

router = APIRouter()


def _ctx(values, error=None, saved=False):
    return {
        "specs": settings_store.SPECS,
        "values": values,
        "error": error,
        "saved": saved,
    }


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_session)):
    return templates.TemplateResponse(
        request, "settings.html", _ctx(settings_store.get_all(db))
    )


@router.post("/settings", response_class=HTMLResponse)
async def settings_save(request: Request, db: Session = Depends(get_session)):
    form = {k: str(v) for k, v in (await request.form()).items()}
    try:
        values = settings_store.save(db, form)
        ctx, status = _ctx(values, saved=True), 200
    except settings_store.SettingError as e:
        # Re-show what was typed so the user can fix it.
        values = {**settings_store.get_all(db), **form}
        ctx, status = _ctx(values, error=str(e)), 422
    # HTMX swaps only the form; a plain POST (no JS) gets the full page.
    template = "partials/settings_form.html" if request.headers.get("HX-Request") else "settings.html"
    return templates.TemplateResponse(request, template, ctx, status_code=status)
