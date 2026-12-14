"""Rebuild data/hsk/hsk3_words.json from the raw hsk3-vocabulary download.

The raw file is not committed. See data/hsk/README.md for the source URL and licence.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "hsk3_words.json"
OUT = HERE.parent / "hsk3_words.json"


def main() -> None:
    source = json.loads(RAW.read_text(encoding="utf-8"))
    merged: dict[tuple[str, str], dict] = {}
    order: list[tuple[str, str]] = []

    for record in source:
        key = (record["hanzi"], record["pinyin"])
        band = 7 if record["level"] == "7-9" else int(record["level"])
        if key not in merged:
            merged[key] = {
                "hanzi": record["hanzi"],
                "traditional": record["traditional"],
                "pinyin": record["pinyin"],
                "pinyin_numbered": record["pinyin_numbered"],
                "meanings": [s.strip() for s in record["en"].split(";") if s.strip()],
                "hsk_band": band,
                "frequency_rank": record.get("freq_rank"),
                "source": "hsk30",
                "pos": record.get("pos_en") or [],
                "sense": record.get("sense"),
                "example_zh": record.get("example_zh"),
                "example_pinyin": record.get("example_pinyin"),
                "example_en": record.get("example_en"),
                "hsk2_level": record.get("hsk2_level"),
                "change": record.get("change"),
                "topic_tags": record.get("topic_tags") or [],
                "official_no": record.get("no"),
            }
            order.append(key)
            continue
        item = merged[key]
        for meaning in record["en"].split(";"):
            meaning = meaning.strip()
            if meaning and meaning not in item["meanings"]:
                item["meanings"].append(meaning)
        for part in record.get("pos_en") or []:
            if part not in item["pos"]:
                item["pos"].append(part)
        item["hsk_band"] = min(item["hsk_band"], band)

    output = [merged[key] for key in order]
    OUT.write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    counts: dict[int, int] = {}
    for item in output:
        counts[item["hsk_band"]] = counts.get(item["hsk_band"], 0) + 1
    print(f"{len(source)} syllabus entries -> {len(output)} rows; bands {counts}")


if __name__ == "__main__":
    main()
