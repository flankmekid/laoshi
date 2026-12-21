from app.services.tokenize import (
    candidate_words,
    compose_traditional,
    numbered_to_marked,
    pinyin_for,
    plain_pinyin,
    segment_text,
)

VOCAB = {
    "你好": {"id": 1, "pinyin": "nǐ hǎo", "meanings": ["hello"], "hsk_band": 1},
    "世界": {"id": 2, "pinyin": "shì jiè", "meanings": ["world"], "hsk_band": 2},
    "我": {"id": 3, "pinyin": "wǒ", "meanings": ["I", "me"], "hsk_band": 1},
    "爱": {"id": 4, "pinyin": "ài", "meanings": ["to love"], "hsk_band": 1},
}


def lookup(piece):
    return VOCAB.get(piece)


def test_oh_reading_depends_on_context():
    for text, tone in [
        ("哦, now 我知道.", "ò"), ("哦 with a falling tone", "ò"),
        ("哦？", "ó"), ("哦 with a rising tone", "ó"), ("哦", "ò"),
    ]:
        assert segment_text(text, lookup)[0]["pinyin"] == tone


def test_segments_mixed_text_and_keeps_every_character():
    text = "你好，世界！I love 你好。"
    tokens = segment_text(text, lookup, known_ids={1}, target_ids={3})
    assert "".join(t["text"] for t in tokens) == text
    zh = [t for t in tokens if t["lang"] == "zh"]
    assert [t["text"] for t in zh] == ["你好", "世界", "你好"]
    assert zh[0]["known"] is True and zh[0]["is_new"] is False
    assert zh[0]["pinyin"] == "nǐ hǎo"
    assert zh[1]["word_id"] == 2 and zh[1]["is_new"] is True
    assert zh[2]["is_target"] is False


def test_unknown_hanzi_gets_pinyin_fallback_and_is_new():
    tokens = segment_text("猫", lookup)
    zh = [t for t in tokens if t["lang"] == "zh"]
    assert len(zh) == 1
    assert zh[0]["word_id"] is None
    assert zh[0]["pinyin"]
    assert zh[0]["is_new"] is True
    assert zh[0]["known"] is False


def test_english_and_punctuation_tokens():
    tokens = segment_text("Hello, world!", lookup)
    assert [t["text"] for t in tokens] == ["Hello", ",", " ", "world", "!"]
    assert [t["lang"] for t in tokens] == ["en", "punct", "space", "en", "punct"]


def test_candidate_words_are_distinct_chinese_pieces():
    pieces = candidate_words("你好世界，你好")
    assert "你好" in pieces
    assert len(pieces) == len(set(pieces))
    assert all(piece != "，" for piece in pieces)


def test_pinyin_helpers():
    assert pinyin_for("你好") == "nǐ hǎo"
    assert plain_pinyin("nǚ hái") == "nvhai"
    assert plain_pinyin("hǎo") == "hao"
    assert numbered_to_marked("ni3 hao3") == "nǐ hǎo"
    assert numbered_to_marked("nu:3") == "nǚ"
    assert numbered_to_marked("lv4") == "lǜ"
    assert numbered_to_marked("ma5") == "ma"
    assert numbered_to_marked("xi1 an1") == "xī ān"


def test_compounds_without_an_entry_get_a_traditional_form_from_their_parts():
    words = {"慢慢": {"id": 1, "traditional": None}, "说": {"id": 2, "traditional": "說"}}
    assert compose_traditional("慢慢说", words.get) == "慢慢說"
    assert compose_traditional("喵", words.get) == "喵"
