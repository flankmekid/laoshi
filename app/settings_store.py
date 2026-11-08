"""Typed access to the key/value `settings` table.

Every known setting has a default here, so the table can start empty.
Values are stored as text and parsed on read.
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Setting


@dataclass(frozen=True)
class SettingSpec:
    key: str
    label: str
    kind: str  # "int" | "bool" | "str"
    default: Any
    min: int | None = None
    max: int | None = None
    help: str = ""
    choices: tuple[str, ...] = ()


SPECS: dict[str, SettingSpec] = {
    s.key: s
    for s in [
        SettingSpec("hsk_level", "HSK level", "int", 1, min=1, max=9,
                    help="Tutor replies are pitched at this level."),
        SettingSpec("daily_new_cards", "New cards per day", "int", 10, min=0, max=200),
        SettingSpec("show_english", "Show English by default", "bool", True,
                    help="If off, English is shown only on tap."),
        SettingSpec("tts_voice", "TTS voice", "str", "zf_xiaoxiao",
                    help="Kokoro Mandarin voice (zf = female, zm = male). Cached audio keeps the old voice.",
                    choices=("zf_xiaobei", "zf_xiaoni", "zf_xiaoxiao", "zf_xiaoyi",
                             "zm_yunjian", "zm_yunxi", "zm_yunxia", "zm_yunyang")),
        SettingSpec("llm_model", "LLM model", "str", "",
                    help="Blank = provider default (deepseek-flash). Other DeepSeek option: deepseek-v4-pro."),
    ]
}


class SettingError(ValueError):
    pass


def _parse(spec: SettingSpec, raw: str) -> Any:
    if spec.kind == "int":
        try:
            v = int(raw)
        except ValueError as e:
            raise SettingError(f"{spec.label} must be a whole number") from e
        if spec.min is not None and v < spec.min:
            raise SettingError(f"{spec.label} must be at least {spec.min}")
        if spec.max is not None and v > spec.max:
            raise SettingError(f"{spec.label} must be at most {spec.max}")
        return v
    if spec.kind == "bool":
        return raw.lower() in ("1", "true", "on", "yes")
    raw = raw.strip()
    if spec.choices and raw not in spec.choices:
        raise SettingError(f"{spec.label} must be one of: {', '.join(spec.choices)}")
    return raw


def _dump(spec: SettingSpec, value: Any) -> str:
    if spec.kind == "bool":
        return "true" if value else "false"
    return str(value)


def get_all(db: Session) -> dict[str, Any]:
    values = {k: s.default for k, s in SPECS.items()}
    for row in db.scalars(select(Setting)):
        spec = SPECS.get(row.key)
        if spec is None:
            continue
        try:
            values[row.key] = _parse(spec, row.value)
        except SettingError:
            pass  # bad stored value: fall back to default
    return values


def get(db: Session, key: str) -> Any:
    return get_all(db)[key]


def save(db: Session, form: dict[str, str]) -> dict[str, Any]:
    """Validate all fields first, then write. Raises SettingError on bad input.

    Bool fields absent from the form (unchecked checkbox) are saved as False.
    """
    parsed: dict[str, Any] = {}
    for key, spec in SPECS.items():
        if spec.kind == "bool":
            parsed[key] = _parse(spec, form.get(key, "false"))
        elif key in form:
            parsed[key] = _parse(spec, form[key])
    for key, value in parsed.items():
        db.merge(Setting(key=key, value=_dump(SPECS[key], value)))
    db.commit()
    return get_all(db)
