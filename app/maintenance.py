"""Scheduled jobs, run by one background task inside the app:

* audio cleanup: delete recordings and synthesized audio older than 7 days (text is kept)
* nightly backup: SQLite online backup (same API as the sqlite3 CLI's .backup) at 03:00
  local time, keeping the newest 14 files

The loop wakes every 10 minutes and runs whatever is due, so a restart never skips a night.
"""

import asyncio
import logging
import os
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models import Turn

log = logging.getLogger("laoshi.maintenance")

AUDIO_MAX_AGE = timedelta(days=7)
BACKUP_HOUR = 3
BACKUP_KEEP = 14
TICK_SECONDS = 600


def cleanup_audio(db: Session, audio_dir: Path, now: float | None = None,
                  max_age: timedelta = AUDIO_MAX_AGE) -> int:
    """Delete audio files older than max_age and clear turns.audio_path for them."""
    cutoff = (now or time.time()) - max_age.total_seconds()
    removed: list[str] = []
    for sub in ("rec", "tts"):
        folder = audio_dir / sub
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            try:
                if f.is_file() and f.stat().st_mtime < cutoff:
                    f.unlink()
                    removed.append(f"{sub}/{f.name}")
            except OSError as e:
                log.warning("could not remove %s: %s", f, e)
    if removed:
        for i in range(0, len(removed), 500):
            db.execute(update(Turn).where(Turn.audio_path.in_(removed[i:i + 500]))
                       .values(audio_path=None))
        db.commit()
        log.info("audio cleanup: removed %d files older than %s", len(removed), max_age)
    return len(removed)


def backup_name(day: datetime) -> str:
    return f"laoshi-{day:%Y%m%d}.db"


def backup_database(db_path: Path, backup_dir: Path, now: datetime | None = None,
                    keep: int = BACKUP_KEEP) -> Path:
    """Consistent copy of a live WAL database, then prune old backups."""
    now = now or datetime.now()
    backup_dir.mkdir(parents=True, exist_ok=True)
    target = backup_dir / backup_name(now)
    tmp = target.with_suffix(".tmp")
    src = sqlite3.connect(str(db_path))
    try:
        dst = sqlite3.connect(str(tmp))
        try:
            src.backup(dst)
            ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
            if ok != "ok":
                raise RuntimeError(f"backup integrity check failed: {ok}")
        finally:
            dst.close()
    finally:
        src.close()
    tmp.replace(target)
    old = sorted(backup_dir.glob("laoshi-*.db"))[:-keep] if keep else []
    for f in old:
        f.unlink(missing_ok=True)
    log.info("backup written: %s (%d kB)", target, target.stat().st_size // 1024)
    return target


def latest_backup(backup_dir: Path) -> Path | None:
    files = sorted(backup_dir.glob("laoshi-*.db")) if backup_dir.is_dir() else []
    return files[-1] if files else None


def backup_due(backup_dir: Path, now: datetime) -> bool:
    return now.hour >= BACKUP_HOUR and not (backup_dir / backup_name(now)).exists()


def backup_dir_for(data_dir: Path) -> Path:
    return Path(os.environ.get("LAOSHI_BACKUP_DIR") or data_dir / "backups")


async def run_forever(session_factory, db_path: Path, audio_dir: Path, backup_dir: Path) -> None:
    last_cleanup = 0.0
    while True:
        try:
            now = datetime.now()
            if backup_due(backup_dir, now):
                await asyncio.to_thread(backup_database, db_path, backup_dir, now)
            if time.time() - last_cleanup > 6 * 3600:
                def _cleanup():
                    with session_factory() as s:
                        cleanup_audio(s, audio_dir)
                await asyncio.to_thread(_cleanup)
                last_cleanup = time.time()
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - keep the loop alive; the error is logged
            log.exception("maintenance job failed")
        await asyncio.sleep(TICK_SECONDS)
