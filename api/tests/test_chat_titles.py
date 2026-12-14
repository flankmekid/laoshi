from app.services.chat_titles import sanitize_title, user_title
from app.services.prompts import mode_chat_title


def test_generated_titles_are_at_most_five_words():
    assert sanitize_title("Buying fruit at a busy morning market") == "Buying fruit at a busy"
    assert sanitize_title('  "Ordering noodles"  ') == "Ordering noodles"
    assert sanitize_title("Noodles   and\ntea") == "Noodles and tea"
    assert sanitize_title("   ") == ""


def test_user_rename_keeps_its_own_words_but_is_a_single_line():
    assert user_title("  A  longer   custom title ") == "A longer custom title"
    assert user_title("") == ""


def test_title_prompt_asks_for_a_short_english_title():
    prompt = mode_chat_title()
    assert "English only" in prompt
    assert "at most 5 words" in prompt
    assert '"title"' in prompt
