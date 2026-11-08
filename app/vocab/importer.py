"""CSV import of HSK word lists.

Accepted shapes:
  * A header row naming the columns. Recognised names (any case):
      hanzi / simplified / word / chinese / 汉字 / 词语
      pinyin / 拼音                      (optional; filled by pypinyin when blank)
      english / meaning / definition / translation / 英文
      hsk / hsk_level / level           (optional)
  * No header: columns are positional  hanzi, pinyin, english[, hsk_level].
The delimiter (comma, tab, semicolon) is detected. UTF-8 (with or without BOM) or GB18030.
"""

import csv
import io
import re
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import srs
from app.models import Word
from app.vocab import pinyin as py

HEADER_ALIASES = {
    "hanzi": {"hanzi", "simplified", "word", "chinese", "汉字", "词语", "简体"},
    "pinyin": {"pinyin", "拼音"},
    "english": {"english", "meaning", "meanings", "definition", "definitions",
                "translation", "英文", "gloss"},
    "hsk_level": {"hsk", "hsk_level", "hsklevel", "level"},
}
POSITIONAL = ["hanzi", "pinyin", "english", "hsk_level"]
MAX_BYTES = 5 * 1024 * 1024
HAN_RE = re.compile(r"[㐀-鿿豈-﫿]")


@dataclass
class ImportResult:
    added: int = 0
    duplicates: int = 0
    pinyin_filled: int = 0
    errors: list[str] = field(default_factory=list)


def _decode(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than 5 MB")
    for enc in ("utf-8-sig", "gb18030"):  # GB18030 is common for lists made in China
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    raise ValueError("File is not UTF-8 or GB18030 text")


def _header_map(row: list[str]) -> dict[str, int] | None:
    mapping: dict[str, int] = {}
    for i, cell in enumerate(row):
        name = cell.strip().lower().replace(" ", "_")
        for field_name, aliases in HEADER_ALIASES.items():
            if name in aliases and field_name not in mapping:
                mapping[field_name] = i
    return mapping if "hanzi" in mapping and "english" in mapping else None


def parse_level(raw: str) -> int | None:
    m = re.search(r"\d+", raw or "")
    if not m:
        return None
    v = int(m.group())
    return v if 1 <= v <= 9 else None


def parse_rows(text: str) -> tuple[list[dict[str, str]], list[str]]:
    """Return (rows, errors). Each row has hanzi, pinyin, english, hsk_level as raw strings."""
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",\t;")
    except csv.Error:
        dialect = csv.excel
    rows = [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    if not rows:
        return [], ["File is empty"]

    mapping = _header_map(rows[0])
    if mapping is not None:
        data_rows, first_line = rows[1:], 2
    elif rows[0] and HAN_RE.search(rows[0][0]):
        mapping = {name: i for i, name in enumerate(POSITIONAL)}
        data_rows, first_line = rows, 1
    else:
        return [], ["Could not find the hanzi and english columns. "
                    "Add a header row: hanzi,pinyin,english,hsk_level"]

    out, errors = [], []
    for n, r in enumerate(data_rows, start=first_line):
        row = {f: (r[mapping[f]].strip() if f in mapping and mapping[f] < len(r) else "")
               for f in POSITIONAL}
        if not row["hanzi"]:
            errors.append(f"Line {n}: no hanzi")
        elif not HAN_RE.search(row["hanzi"]):
            errors.append(f"Line {n}: '{row['hanzi']}' has no Chinese characters")
        elif not row["english"]:
            errors.append(f"Line {n}: no English for {row['hanzi']}")
        else:
            out.append(row)
    return out, errors


def _dedupe_key(hanzi: str, pinyin: str) -> tuple[str, str]:
    """Same word if same hanzi and same tone-marked pinyin, ignoring spaces and case.
    Keeps tones, so 好 hǎo and 好 hào stay separate words."""
    return hanzi, "".join(pinyin.split()).lower()


def import_csv(db: Session, data: bytes, *, source: str,
               default_level: int | None = None) -> ImportResult:
    result = ImportResult()
    try:
        text = _decode(data)
    except ValueError as e:
        result.errors.append(str(e))
        return result

    rows, result.errors = parse_rows(text)
    import_rows(db, rows, source=source, default_level=default_level, result=result)
    return result


def import_rows(db: Session, rows: list[dict[str, str]], *, source: str,
                default_level: int | None = None, result: ImportResult | None = None) -> ImportResult:
    """Add validated rows (hanzi, pinyin, english, hsk_level as strings) as words with new
    cards. Shared by the CSV and PDF importers."""
    result = result or ImportResult()
    existing = {_dedupe_key(h, p) for h, p in db.execute(select(Word.hanzi, Word.pinyin))}

    for row in rows:
        hanzi = row["hanzi"]
        if row["pinyin"]:
            pinyin = py.normalize(row["pinyin"])
        else:
            pinyin = py.from_hanzi(hanzi)
            result.pinyin_filled += 1
        key = _dedupe_key(hanzi, pinyin)
        if key in existing:
            result.duplicates += 1
            continue
        existing.add(key)
        word = Word(
            hanzi=hanzi,
            pinyin=pinyin,
            pinyin_plain=py.plain(pinyin),
            english=row["english"],
            hsk_level=parse_level(row["hsk_level"]) or default_level,
            source=source[:64],
        )
        word.card = srs.new_card()
        db.add(word)
        result.added += 1
    db.commit()
    return result
