import random

from app.services.tests_gen import (
    build_band_test,
    grade_test,
    public_items,
    sentence_tokens,
)

HANZI = [
    "苹果", "香蕉", "学校", "老师", "学生", "朋友", "电脑", "手机", "汽车", "火车",
    "飞机", "米饭", "面条", "牛奶", "咖啡", "早上", "晚上", "今天", "明天", "昨天",
    "喜欢", "觉得", "知道", "学习", "工作", "休息", "运动", "游泳", "跑步", "唱歌",
    "跳舞", "漂亮", "高兴", "快乐", "安静", "热闹", "便宜", "干净", "舒服", "重要",
]


def pool(n: int = 40) -> list[dict]:
    words = []
    for i in range(n):
        hanzi = HANZI[i % len(HANZI)] + ("" if i < len(HANZI) else str(i))
        words.append(
            {
                "id": i + 1,
                "hanzi": hanzi,
                "pinyin": f"pinyin{i}",
                "meanings": [f"meaning {i}"],
                "example_zh": f"我爱{hanzi}和朋友",
                "example_en": f"I love {i}.",
            }
        )
    return words


def correct_answer(item):
    if item["type"] == "word_order":
        return item["answer_text"]
    return item["answer_index"]


def test_band_test_has_twenty_items_of_the_planned_types():
    rng = random.Random(42)
    items = build_band_test(pool(), rng=rng)
    assert len(items) == 20
    types = [item["type"] for item in items]
    assert types.count("meaning") == 8
    assert types.count("reading") == 8
    assert types.count("word_order") == 4
    assert len({item["word_id"] for item in items}) == 20
    for item in items:
        if item["type"] == "word_order":
            assert len(item["tokens"]) >= 3
            assert "answer_text" in item
        else:
            assert len(item["choices"]) == 4
            assert 0 <= item["answer_index"] < 4


def test_listening_band_test_has_four_listening_items():
    items = build_band_test(pool(), rng=random.Random(7), listening=True)
    types = [item["type"] for item in items]
    assert types.count("listening") == 4
    assert types.count("meaning") == 6
    assert types.count("reading") == 6
    assert types.count("word_order") == 4
    listening = [i for i in items if i["type"] == "listening"]
    assert all(i["choices"] and i["prompt"].startswith("Listen") for i in listening)


def test_meaning_options_are_the_target_meaning_and_three_distractors():
    items = build_band_test(pool(), rng=random.Random(3))
    meaning_items = [i for i in items if i["type"] == "meaning"]
    for item in meaning_items:
        expected = f"meaning {item['word_id'] - 1}"
        assert item["choices"][item["answer_index"]] == expected
        assert len(set(item["choices"])) == 4


def test_public_items_do_not_leak_answers():
    items = build_band_test(pool(), rng=random.Random(11))
    public = public_items(items)
    for item in public:
        assert "answer_index" not in item
        assert "answer_text" not in item
        assert "word_id" not in item


def test_perfect_score_passes():
    items = build_band_test(pool(), rng=random.Random(5))
    answers = [correct_answer(item) for item in items]
    result = grade_test(items, answers)
    assert result["score"] == 100.0
    assert result["passed"] is True
    assert result["correct"] == 20


def test_sixteen_of_twenty_is_a_pass_and_fifteen_is_not():
    items = build_band_test(pool(), rng=random.Random(5))
    answers = [correct_answer(item) for item in items]
    wrong = answers.copy()
    for i in range(4):
        wrong[i] = "definitely not the answer" if items[i]["type"] == "word_order" else 99
    assert grade_test(items, wrong)["passed"] is True
    assert grade_test(items, wrong)["score"] == 80.0

    wrong[4] = "definitely not the answer" if items[4]["type"] == "word_order" else 99
    result = grade_test(items, wrong)
    assert result["passed"] is False
    assert result["score"] == 75.0


def test_word_order_grading_ignores_spaces():
    sentence = "我爱苹果和朋友"
    tokens = sentence_tokens(sentence)
    item = {
        "index": 0,
        "type": "word_order",
        "word_id": 1,
        "prompt": "I love apples and friends.",
        "tokens": ["苹果", "我", "和", "爱", "朋友"],
        "answer_text": sentence,
    }
    assert grade_test([item], ["我 爱 苹果 和 朋友"])["items"][0]["correct"] is True
    assert grade_test([item], ["".join(tokens)])["items"][0]["correct"] is True
    assert grade_test([item], ["朋友和爱我苹果"])["items"][0]["correct"] is False


def test_unanswered_items_are_wrong():
    items = build_band_test(pool(), rng=random.Random(5))[:3]
    result = grade_test(items, [None, None, None])
    assert result["correct"] == 0
    assert result["score"] == 0.0
    assert result["passed"] is False
