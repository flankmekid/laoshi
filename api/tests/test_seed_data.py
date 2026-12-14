import gzip
from pathlib import Path

from app.seed_words import iter_cedict, load_hsk

DATA = Path(__file__).resolve().parents[2] / "data" / "hsk"


def test_hsk_seed_file_is_merged_and_unique():
    rows = load_hsk(DATA / "hsk3_words.json")
    assert len(rows) == 10959
    assert len({(row[0], row[2]) for row in rows}) == len(rows)
    bands = {row[6] for row in rows}
    assert bands == {1, 2, 3, 4, 5, 6, 7}
    meanings = next(row[5] for row in rows if row[0] == "爱")
    assert "to love" in meanings


def test_cedict_parser_reads_entries_and_pinyin(tmp_path):
    sample = tmp_path / "cedict.txt.gz"
    with gzip.open(sample, "wt", encoding="utf-8") as handle:
        handle.write("# CC-CEDICT test file\n")
        handle.write("漢 汉 [han4] /Chinese/ethnic Han/\n")
        handle.write("你 你 [ni3] /you (informal)/\n")
        handle.write("bad line without brackets\n")
    rows = list(iter_cedict(sample))
    assert len(rows) == 2
    assert rows[0][0] == "汉"
    assert rows[0][1] == "漢"
    assert rows[0][2] == "hàn"
    assert rows[0][3] == "han4"
    assert '["Chinese", "ethnic Han"]' in rows[0][5]
    assert rows[0][8] == "cc-cedict"


def test_committed_cedict_file_exists():
    path = DATA / "cedict_1_0_ts_utf-8_mdbg.txt.gz"
    assert path.exists() and path.stat().st_size > 1_000_000
