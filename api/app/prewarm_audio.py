"""Pre-generate TTS audio for HSK 1-3 words and their example sentences.

Run as a low-priority background job (``python -m app.prewarm_audio``). Existing
audio files are skipped, so an interrupted run resumes where it stopped.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from collections.abc import Iterable, Sequence
from typing import Any

from app.config import get_settings
from app.db import Database
from app.schemas import UserSettings
from app.services.speech import AudioStore, SpeechError, SpeechService, audio_cache_name

log = logging.getLogger("laoshi.prewarm")

WARM_BANDS = (1, 2, 3)


def audio_texts(rows: Iterable[dict[str, Any]]) -> list[str]:
    """Word hanzi plus example sentence for each row, in order, without duplicates."""
    texts: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for value in (row.get("hanzi"), row.get("example_zh")):
            text = (value or "").strip()
            if text and text not in seen:
                seen.add(text)
                texts.append(text)
    return texts


async def word_rows(db: Database, bands: Sequence[int] = WARM_BANDS) -> list[dict[str, Any]]:
    async with db.pool.connection() as conn:
        cur = await conn.execute(
            "select hanzi, example_zh from public.words "
            "where hsk_band = any(%s) "
            "order by hsk_band, frequency_rank nulls last, id",
            (list(bands),),
        )
        return list(await cur.fetchall())


async def target_voices(db: Database) -> list[tuple[str, str | None]]:
    """Provider + voice for the owner's profile, with the Kokoro default."""
    async with db.pool.connection() as conn:
        cur = await conn.execute(
            "select p.settings, c.voice_id "
            "from public.profiles p "
            "left join lateral ("
            "  select voice_id from public.characters "
            "  where user_id = p.user_id order by active desc, created_at asc limit 1"
            ") c on true "
            "order by p.created_at"
        )
        rows = list(await cur.fetchall())
    targets: list[tuple[str, str | None]] = []
    for row in rows:
        raw = row.get("settings") or {}
        try:
            settings = UserSettings(**raw)
        except Exception:  # noqa: BLE001 - a bad settings row should not stop the job
            settings = UserSettings()
        target = (settings.tts_provider or "local", row.get("voice_id"))
        if target not in targets:
            targets.append(target)
    return targets or [("local", None)]


async def prewarm(
    speech: SpeechService,
    texts: Sequence[str],
    *,
    provider: str,
    voice_id: str | None = None,
    log_prefix: str = "",
) -> dict[str, int]:
    """Synthesize every missing text. Cached files make this resumable."""
    counts = {"total": len(texts), "cached": 0, "generated": 0, "failed": 0}
    for index, text in enumerate(texts, start=1):
        name = audio_cache_name(text, voice_id, provider)
        if speech.store.read(name) is not None:
            counts["cached"] += 1
            continue
        try:
            await speech.tts(text=text, voice_id=voice_id, provider=provider)
            counts["generated"] += 1
            log.info(
                "%s%d/%d generated %r (%s)",
                log_prefix,
                index,
                len(texts),
                text,
                name,
            )
        except (SpeechError, ValueError) as e:
            counts["failed"] += 1
            log.warning("%s%d/%d failed %r: %s", log_prefix, index, len(texts), text, e)
    return counts


async def run(args: argparse.Namespace) -> dict[str, int]:
    settings = get_settings()
    db = Database(settings.database_url)
    await db.open()
    speech = SpeechService(
        stt_url=settings.stt_service_url,
        tts_url=settings.tts_service_url,
        store=AudioStore(settings.var_dir / "audio"),
        enabled=settings.voice_enabled,
    )
    try:
        rows = await word_rows(db, args.bands)
        texts = audio_texts(rows)
        if args.limit:
            texts = texts[: args.limit]
        targets = (
            [(args.provider, args.voice_id)]
            if args.provider
            else await target_voices(db)
        )
        totals = {"total": 0, "cached": 0, "generated": 0, "failed": 0}
        for target_index, (provider, voice_id) in enumerate(targets, start=1):
            if provider != "local" and not args.provider:
                log.info("Skipping bulk cloud synthesis. Requested clips are cached on demand.")
                continue
            counts = await prewarm(
                speech,
                texts,
                provider=provider,
                voice_id=voice_id,
                log_prefix=f"[{target_index}/{len(targets)}] ",
            )
            for key, value in counts.items():
                totals[key] += value
        totals["total"] = len(texts)
        log.info("prewarm complete: %s", totals)
        return totals
    finally:
        await speech.aclose()
        await db.close()


def _nice(value: int) -> None:
    if value <= 0 or not hasattr(os, "nice"):
        return
    try:
        os.nice(value)
    except OSError:
        log.warning("could not lower process priority")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", default=None, help="override the TTS provider")
    parser.add_argument("--voice-id", default=None, help="override the TTS voice id")
    parser.add_argument(
        "--band", dest="bands", type=int, action="append", choices=WARM_BANDS,
        help="HSK band to warm (default 1, 2 and 3)",
    )
    parser.add_argument("--limit", type=int, default=0, help="only warm the first N texts")
    parser.add_argument("--nice", type=int, default=10, help="nice increment (default 10)")
    args = parser.parse_args(argv)
    if not args.bands:
        args.bands = list(WARM_BANDS)
    return args


async def _main(args: argparse.Namespace) -> int:
    if os.getenv("LAOSHI_TTS_IMAGE") == "tts-edge" and not args.provider:
        log.info("Edge-only deployment. Speech will be generated on demand.")
        return 0
    _nice(args.nice)
    totals = await run(args)
    return 1 if totals.get("failed") else 0


def main(argv: Sequence[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args(argv)
    return asyncio.run(_main(args))


if __name__ == "__main__":
    sys.exit(main())
