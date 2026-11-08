from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db import get_session

router = APIRouter()


@router.get("/health")
def health(request: Request, db: Session = Depends(get_session)) -> JSONResponse:
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    status = 200 if db_ok else 503
    return JSONResponse(
        {"status": "ok" if db_ok else "error", "db": "ok" if db_ok else "error",
         "voice": request.app.state.voice.state},
        status_code=status,
    )
