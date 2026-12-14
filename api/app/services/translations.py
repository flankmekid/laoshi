"""Translation display rules (Translations setting).

Auto shows a full English translation up to HSK 2, asks the user to tap at
HSK 3-4, and turns translations off from HSK 5. Explicit preferences win.
"""

from __future__ import annotations

AUTO_ALWAYS_UP_TO = 2
AUTO_OFF_FROM = 5
_EXPLICIT = {"always", "tap", "off"}


def resolve_translation_mode(preference: str | None, level: int | None) -> str:
    if preference in _EXPLICIT:
        return str(preference)
    value = 0 if level is None else max(0, int(level))
    if value <= AUTO_ALWAYS_UP_TO:
        return "always"
    if value < AUTO_OFF_FROM:
        return "tap"
    return "off"
