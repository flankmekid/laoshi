from app.schemas import ChatReply, IdleLineOut, UserSettings
from app.services.prompts import CHAT_LINE_FORMAT, mode_idle
from app.services.sessions import message_public
from app.services.translations import resolve_translation_mode


def test_auto_mode_follows_the_level_estimate():
    assert resolve_translation_mode("auto", 0) == "always"
    assert resolve_translation_mode("auto", 1) == "always"
    assert resolve_translation_mode("auto", 2) == "always"
    assert resolve_translation_mode("auto", 3) == "tap"
    assert resolve_translation_mode("auto", 4) == "tap"
    assert resolve_translation_mode("auto", 5) == "off"
    assert resolve_translation_mode("auto", 7) == "off"


def test_explicit_translation_preferences_win():
    assert resolve_translation_mode("always", 7) == "always"
    assert resolve_translation_mode("tap", 1) == "tap"
    assert resolve_translation_mode("off", 1) == "off"
    # Unknown stored values fall back to Auto.
    assert resolve_translation_mode("bogus", 4) == "tap"


def test_translations_default_to_auto():
    assert UserSettings().translations == "auto"
    assert UserSettings(translations="tap").translations == "tap"


def test_translation_is_part_of_the_same_reply_contract():
    reply = ChatReply(reply="你好!", translation="Hello!")
    assert reply.translation == "Hello!"
    line = IdleLineOut(text="你好!", translation="Hello!")
    assert line.translation == "Hello!"
    # Old replies without the field still validate.
    assert ChatReply(reply="你好!").translation == ""


def test_chat_and_idle_prompts_ask_for_a_full_translation():
    # Only phrases with Mandarin carry a translation, so English is never shown twice.
    assert '"en" is needed only when "t" contains Mandarin' in CHAT_LINE_FORMAT
    idle = mode_idle(band=1, known=[], due=[], count=3)
    assert '"translation"' in idle


def test_message_public_exposes_the_stored_translation():
    row = {
        "id": 7,
        "session_id": "s1",
        "role": "assistant",
        "text": "你好",
        "translation": "Hello",
        "tokens": [],
        "audio_url": None,
        "expression": "happy",
        "extra": {},
        "created_at": None,
    }
    assert message_public(row)["translation"] == "Hello"
