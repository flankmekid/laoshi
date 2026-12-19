from app.services.codeswitch import mandarin_share, target_ratio, validate, vocabulary_reach


def tokens():
    return [
        {"text": "你好", "lang": "zh", "known": True, "is_target": False},
        {"text": "朋友", "lang": "zh", "known": False, "is_target": False},
        {"text": "hello", "lang": "en"},
        {"text": "老师", "lang": "zh", "known": False, "is_target": True},
        {"text": "，", "lang": "punct"},
        {"text": " ", "lang": "space"},
    ]


def test_ratio_rises_with_level_and_switch_speed():
    low = target_ratio(1, 0.2)
    assert target_ratio(4, 0.2) > low
    assert target_ratio(1, 0.9) > low
    assert 0.05 <= low
    assert target_ratio(7, 1.0) <= 0.6


def test_immersion_grows_without_a_jump():
    # Finishing a band used to switch the whole reply to Chinese. Now each word adds a little.
    def share(known_in_band_two: float) -> float:
        level = 2 if known_in_band_two >= 0.8 else 1
        return mandarin_share(vocabulary_reach(level, [0.95, known_in_band_two]), 0.5)

    steps = [share(percent / 100) for percent in range(101)]
    assert steps == sorted(steps)
    assert max(b - a for a, b in zip(steps, steps[1:])) < 0.005
    assert mandarin_share(0, 0.5) == 0.2
    assert mandarin_share(7, 0.5) == 0.95


def test_only_chinese_words_count():
    result = validate(tokens(), 0.1)
    assert result.chinese_words == 3
    assert result.unknown_count == 1  # 朋友 only; 你好 is known and 老师 is a target
    assert result.passed is True
    assert result.extra_indexes == ()

    english = [{"text": "word", "lang": "en"}] * 100
    assert validate(tokens() + english, 0.1).allowance == result.allowance


def test_over_allowance_marks_the_extra_indexes():
    new = {"lang": "zh", "known": False, "is_target": False}
    extra = tokens() + [{"text": "苹果", **new}, {"text": "香蕉", **new}]
    result = validate(extra, 0.01)
    assert result.allowance == 2
    assert result.unknown_count == 3
    assert result.passed is False
    assert result.extra_indexes == (7,)


def test_empty_reply_passes():
    result = validate([], 0.5)
    assert result.passed is True
    assert result.allowance == 0
