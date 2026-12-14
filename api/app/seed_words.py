"""Seed the shared `words` dictionary (HSK 3.0 + CC-CEDICT).

Idempotent: runs only when `words` is empty. Data licences and provenance are in
data/hsk/README.md.
"""

from __future__ import annotations

import gzip
import json
import logging
import re
import sys
from pathlib import Path
from typing import Any, Iterator

import psycopg
from psycopg import sql

from app.config import get_settings
from app.services.tokenize import numbered_to_marked, plain_pinyin

log = logging.getLogger("laoshi.seed")

_ENTRY = re.compile(r"^(\S+)\s+(\S+)\s+\[([^\]]+)\]\s+/(.*)/\s*$")

COLUMNS = (
    "hanzi", "traditional", "pinyin", "pinyin_numbered", "pinyin_plain",
    "meanings", "hsk_band", "frequency_rank", "source", "pos",
    "example_zh", "example_pinyin", "example_en",
)


def load_hsk(path: Path) -> list[dict[str, Any]]:
    records = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for item in records:
        rows.append(
            (
                item["hanzi"],
                item.get("traditional"),
                item["pinyin"],
                item.get("pinyin_numbered"),
                plain_pinyin(item["pinyin"]),
                json.dumps(item.get("meanings") or [], ensure_ascii=False),
                item.get("hsk_band"),
                item.get("frequency_rank"),
                "hsk30",
                json.dumps(item.get("pos") or [], ensure_ascii=False),
                item.get("example_zh"),
                item.get("example_pinyin"),
                item.get("example_en"),
            )
        )
    return rows


def load_frequency(path: Path) -> dict[str, int]:
    """Load SUBTLEX-CH words in frequency order; the line number is the rank."""
    ranks: dict[str, int] = {}
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for rank, line in enumerate(handle, start=1):
            word = line.strip()
            if word and word not in ranks:
                ranks[word] = rank
    return ranks


def apply_frequency(
    rows: list[tuple[Any, ...]], ranks: dict[str, int], after_last: int
) -> list[tuple[Any, ...]]:
    """Set column 7 (frequency_rank); words absent from the list come after it."""
    ranked = []
    for row in rows:
        values = list(row)
        values[7] = ranks.get(values[0], after_last)
        ranked.append(tuple(values))
    return ranked


def iter_cedict(path: Path) -> Iterator[tuple[str, ...]]:
    """Yield rows for CC-CEDICT entries whose simplified form is not in HSK."""
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if not line or line.startswith("#"):
                continue
            match = _ENTRY.match(line.strip())
            if not match:
                continue
            traditional, simplified, numbered, body = match.groups()
            if not numbered.strip():
                continue
            meanings = [part.strip() for part in body.split("/") if part.strip()]
            marked = numbered_to_marked(numbered)
            yield (
                simplified,
                traditional,
                marked,
                numbered,
                plain_pinyin(marked),
                json.dumps(meanings, ensure_ascii=False),
                None,
                None,
                "cc-cedict",
                "[]",
                None,
                None,
                None,
            )


def _copy_rows(conn: psycopg.Connection, rows: list[tuple[Any, ...]]) -> None:
    statement = sql.SQL(
        "COPY public.words ({columns}) FROM STDIN"
    ).format(columns=sql.SQL(", ").join(map(sql.Identifier, COLUMNS)))
    with conn.cursor() as cur, cur.copy(statement) as copy:
        for row in rows:
            copy.write_row(row)


def seed(dsn: str, data_dir: Path) -> dict[str, int]:
    hsk_path = data_dir / "hsk3_words.json"
    cedict_path = data_dir / "cedict_1_0_ts_utf-8_mdbg.txt.gz"
    frequency_path = data_dir / "subtlex_ch_words.txt.gz"
    if not hsk_path.exists() or not cedict_path.exists() or not frequency_path.exists():
        raise RuntimeError(
            f"seed data missing in {data_dir}; expected hsk3_words.json, "
            "subtlex_ch_words.txt.gz and the CC-CEDICT .gz"
        )

    ranks = load_frequency(frequency_path)
    after_last = max(ranks.values(), default=0) + 1
    hsk_rows = apply_frequency(load_hsk(hsk_path), ranks, after_last)
    hsk_hanzi = {row[0] for row in hsk_rows}
    seen = {(row[0], row[2]) for row in hsk_rows}

    cedict_rows: list[tuple[Any, ...]] = []
    skipped = 0
    for row in iter_cedict(cedict_path):
        if row[0] in hsk_hanzi or (row[0], row[2]) in seen:
            skipped += 1
            continue
        seen.add((row[0], row[2]))
        cedict_rows.append(row)
    cedict_rows = apply_frequency(cedict_rows, ranks, after_last)

    with psycopg.connect(dsn, autocommit=False) as conn:
        existing = conn.execute("select count(*) from public.words").fetchone()[0]
        if existing:
            log.info("words already has %s rows; skipping seed", existing)
            return {"hsk": 0, "cc_cedict": 0, "skipped_existing": existing}
        with conn.transaction():
            _copy_rows(conn, hsk_rows)
            _copy_rows(conn, cedict_rows)
        total = conn.execute("select count(*) from public.words").fetchone()[0]
    counts = {"hsk": len(hsk_rows), "cc_cedict": len(cedict_rows), "total": total, "skipped": skipped}
    log.info("seeded words: %s", counts)
    return counts


def main() -> int:
    settings = get_settings()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    counts = seed(settings.database_url, settings.data_dir)
    print(counts)
    return 0


if __name__ == "__main__":
    sys.exit(main())
