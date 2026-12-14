from app.services.codeswitch import regeneration_feedback, target_ratio, validate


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
    high_level = target_ratio(4, 0.2)
    fast = target_ratio(1, 0.9)
    assert high_level > low
    assert fast > low
    assert 0.05 <= low <= 1.0


def test_ratio_is_capped_and_only_chinese_state_is_full_chinese():
    assert target_ratio(7, 1.0) <= 1.0
    assert target_ratio(2, 0.5, level_coverage=0.9) == 1.0
    assert target_ratio(2, 0.5, speak_only_chinese=True) == 1.0
    assert target_ratio(2, 0.5, level_coverage=0.89) < 1.0


def test_known_and_target_words_are_free():
    result = validate(tokens(), 0.1)
    assert result.total_words == 4
    assert result.unknown_count == 1  # 朋友 only; 你好 known, 老师 target, "hello" English
    assert result.allowance == 1  # ceil(0.1 * 4)
    assert result.passed is True
    assert result.extra_indexes == ()


def test_over_allowance_marks_the_extra_indexes():
    result = validate(tokens(), 0.01)
    assert result.allowance == 1
    assert result.unknown_count == 1
    assert result.passed is True

    extra = tokens() + [{"text": "苹果", "lang": "zh", "known": False, "is_target": False}]
    result = validate(extra, 0.01)
    assert result.total_words == 5
    assert result.allowance == 1
    assert result.unknown_count == 2
    assert result.passed is False
    assert result.extra_indexes == (6,)


def test_feedback_states_counts():
    result = validate(tokens(), 0.01)
    text = regeneration_feedback(result)
    assert "1" in text
    assert "allowance" in text


def test_empty_reply_passes():
    result = validate([], 0.5)
    assert result.passed is True
    assert result.allowance == 0
