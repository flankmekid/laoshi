"""CSV import and pinyin helpers."""

from app.models import Card, Word
from app.vocab import importer
from app.vocab import pinyin as py


def run(db, text: str, **kw):
    return importer.import_csv(db, text.encode("utf-8"), source=kw.pop("source", "test"), **kw)


def test_pinyin_helpers():
    assert py.from_hanzi("你好") == "nǐ hǎo"
    assert py.normalize("ni3 hao3") == "nǐ hǎo"
    assert py.normalize("ni3hao3") == "nǐ hǎo"
    assert py.normalize("lv4se4") == "lǜ sè"
    assert py.normalize("nǐ hǎo") == "nǐ hǎo"
    assert py.plain("Nǐ hǎo") == "nihao"
    assert py.plain("lǜ") == "lv"
    assert py.plain("ni3 hao3") == "nihao"


def test_header_csv(db):
    r = run(db, "hanzi,pinyin,english,hsk_level\n你好,ni3 hao3,hello,1\n谢谢,xièxie,thanks,HSK1\n")
    assert (r.added, r.duplicates, r.errors) == (2, 0, [])
    words = {w.hanzi: w for w in db.query(Word)}
    assert words["你好"].pinyin == "nǐ hǎo"
    assert words["你好"].pinyin_plain == "nihao"
    assert words["谢谢"].hsk_level == 1
    assert db.query(Card).count() == 2


def test_aliases_tabs_bom_and_column_order(db):
    text = "﻿English\tSimplified\tLevel\nwater\t水\t1\n"
    r = run(db, text)
    assert r.added == 1
    w = db.query(Word).one()
    assert (w.hanzi, w.pinyin, w.english, w.hsk_level) == ("水", "shuǐ", "water", 1)
    assert r.pinyin_filled == 1


def test_positional_without_header(db):
    r = run(db, "我,wo3,I; me\n", default_level=2)
    assert r.added == 1
    w = db.query(Word).one()
    assert (w.pinyin, w.english, w.hsk_level) == ("wǒ", "I; me", 2)


def test_quoted_commas_in_english(db):
    r = run(db, 'hanzi,english\n打,"to hit, to play (a sport)"\n')
    assert r.added == 1
    assert db.query(Word).one().english == "to hit, to play (a sport)"


def test_duplicates_skipped_across_imports(db):
    run(db, "hanzi,pinyin,english\n你好,nǐ hǎo,hello\n")
    r = run(db, "hanzi,pinyin,english\n你好,ni3hao3,hi\n好,hǎo,good\n好,hào,to like\n")
    assert (r.added, r.duplicates) == (2, 1)  # 好 hǎo and 好 hào are different words
    assert db.query(Word).count() == 3


def test_bad_rows_reported(db):
    r = run(db, "hanzi,english\n,empty\nabc,not chinese\n水,\n火,fire\n")
    assert r.added == 1
    assert len(r.errors) == 3
    assert r.errors[0].startswith("Line 2")


def test_unrecognised_file(db):
    r = run(db, "foo,bar\n1,2\n")
    assert r.added == 0
    assert "header row" in r.errors[0]


def test_gb18030_file(db):
    r = importer.import_csv(db, "hanzi,english\n茶,tea\n".encode("gb18030"), source="t")
    assert r.added == 1


def test_level_parsing():
    assert importer.parse_level("HSK 3") == 3
    assert importer.parse_level("") is None
    assert importer.parse_level("12") is None
