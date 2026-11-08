import asyncio
from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app import maintenance, settings_store, usage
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


def _page_ctx(request: Request, db: Session) -> dict:
    backup_dir = request.app.state.backup_dir
    latest = maintenance.latest_backup(backup_dir)
    return {
        "months": usage.by_month(db),
        "purposes": usage.by_purpose_this_month(db),
        "llm_name": request.app.state.llm.name,
        "llm_default_model": request.app.state.llm.default_model,
        "voice_state": request.app.state.voice.state,
        "backup_dir": backup_dir,
        "latest_backup": latest,
        "latest_backup_time": datetime.fromtimestamp(latest.stat().st_mtime) if latest else None,
    }


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, backed_up: int = 0, db: Session = Depends(get_session)):
    return templates.TemplateResponse(request, "settings.html", {
        **_ctx(settings_store.get_all(db)), **_page_ctx(request, db), "backed_up": backed_up})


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
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(request, "partials/settings_form.html", ctx, status_code=status)
    return templates.TemplateResponse(request, "settings.html", {**ctx, **_page_ctx(request, db)},
                                      status_code=status)


@router.post("/settings/backup")
async def backup_now(request: Request):
    cfg = request.app.state.config
    await asyncio.to_thread(maintenance.backup_database, cfg.db_path, request.app.state.backup_dir)
    return RedirectResponse("/settings?backed_up=1", status_code=303)
