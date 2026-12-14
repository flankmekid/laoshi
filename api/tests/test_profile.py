import pytest
from pydantic import ValidationError

from app.schemas import PROFILE_ICON_IDS, ProfilePatch


def test_display_name_is_limited_to_32_characters():
    assert ProfilePatch(display_name="a" * 32).display_name == "a" * 32
    with pytest.raises(ValidationError):
        ProfilePatch(display_name="a" * 33)


def test_avatar_url_accepts_only_the_twelve_preset_icons():
    assert len(PROFILE_ICON_IDS) == 12
    assert ProfilePatch(avatar_url="preset:panda").avatar_url == "preset:panda"
    with pytest.raises(ValidationError):
        ProfilePatch(avatar_url="preset:unknown")
    with pytest.raises(ValidationError):
        ProfilePatch(avatar_url="https://example.com/photo.png")
