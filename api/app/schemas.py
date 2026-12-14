from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

Expression = Literal[
    "neutral", "happy", "thinking", "surprised", "proud", "gentle_disappointed"
]
MistakeCategory = Literal["tone", "measure_word", "word_order", "vocab", "grammar"]
MemoryKind = Literal["fact", "preference", "mistake_pattern", "event"]
SessionKind = Literal["review", "chat", "reader", "test"]
AddedFrom = Literal["review", "chat", "reader", "pdf"]
CorrectionStrictness = Literal["inline", "summary"]
ThemePreference = Literal["light", "dark", "system"]

EXPRESSIONS: tuple[str, ...] = (
    "neutral", "happy", "thinking", "surprised", "proud", "gentle_disappointed"
)
MISTAKE_CATEGORIES: tuple[str, ...] = (
    "tone", "measure_word", "word_order", "vocab", "grammar"
)
MEMORY_KINDS: tuple[str, ...] = ("fact", "preference", "mistake_pattern", "event")
PROFILE_ICON_IDS: tuple[str, ...] = (
    "seal", "panda", "bamboo", "tea", "lantern", "crane",
    "koi", "moon", "cloud", "peak", "plum", "orchid",
)

# hsk_band 7 means the HSK 7-9 list (the syllabus does not split it).
MAX_BAND = 7
BAND_LABELS = {1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7-9"}


class TeachingStyle(BaseModel):
    correction_strictness: CorrectionStrictness = "inline"
    pace: float = Field(default=0.5, ge=0, le=1)
    switch_speed: float = Field(default=0.5, ge=0, le=1)


class UserSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    new_words_per_day: int = Field(default=10, ge=0, le=100)
    known_stability_days: int = Field(default=21, ge=1, le=3650)
    voice_enabled: bool = False
    stt_provider: str = "local"
    tts_provider: str = "local"
    llm_model: str | None = None
    autoplay_word_on_reveal: bool = True
    theme: ThemePreference = "system"


DEFAULT_SETTINGS = UserSettings().model_dump()


class CharacterIn(BaseModel):
    name: str = Field(default="Laoshi", min_length=1, max_length=60)
    personality: str = Field(
        default="Warm, patient and playful. Loves small jokes and celebrates effort.",
        max_length=2000,
    )
    teaching_style: TeachingStyle = Field(default_factory=TeachingStyle)
    voice_id: str | None = None
    avatar_parts: dict[str, Any] = Field(default_factory=dict)


class CharacterPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    personality: str | None = Field(default=None, max_length=2000)
    teaching_style: TeachingStyle | None = None
    voice_id: str | None = None
    avatar_parts: dict[str, Any] | None = None
    active: bool | None = None


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=32)
    avatar_url: str | None = Field(default=None, max_length=500)
    settings: dict[str, Any] | None = None

    @field_validator("avatar_url")
    @classmethod
    def valid_profile_icon(cls, value: str | None) -> str | None:
        if value is None:
            return value
        if not value.startswith("preset:") or value[7:] not in PROFILE_ICON_IDS:
            raise ValueError("avatar_url must be one of the preset profile icons")
        return value


class ReviewAnswerIn(BaseModel):
    user_word_id: int
    rating: int = Field(ge=1, le=4)
    duration_ms: int | None = Field(default=None, ge=0, le=3_600_000)
    session_id: UUID | None = None


class DeckItem(BaseModel):
    word_id: int | None = None
    hanzi: str | None = Field(default=None, min_length=1, max_length=20)
    pinyin: str | None = None
    meanings: list[str] | None = None


class DeckAddIn(BaseModel):
    items: list[DeckItem] = Field(min_length=1, max_length=200)
    added_from: AddedFrom = "review"


class SessionIn(BaseModel):
    kind: Literal["review", "chat"]
    topic: str | None = Field(default=None, max_length=300)
    character_id: UUID | None = None


class ChatMessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


class PracticeAnswerIn(BaseModel):
    index: int = Field(ge=0, le=10)
    answer: str = Field(min_length=1, max_length=2000)


class TestCreateIn(BaseModel):
    band: int = Field(ge=1, le=MAX_BAND)
    kind: Literal["band"] = "band"


class TestSubmitIn(BaseModel):
    answers: list[int | str | None]


class ReaderIn(BaseModel):
    topic: str = Field(default="daily life", min_length=1, max_length=200)
    length: Literal["short", "medium"] = "short"


class TtsIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    voice_id: str | None = None
    provider: str | None = None


# --- LLM response contracts -------------------------------------------------


class Correction(BaseModel):
    original: str = ""
    corrected: str
    category: MistakeCategory | None = None
    note: str = ""


class ChatReply(BaseModel):
    reply: str = Field(min_length=1)
    expression: Expression = "neutral"
    corrections: list[Correction] = Field(default_factory=list)


class Reaction(BaseModel):
    text: str = Field(min_length=1)
    expression: Expression = "neutral"


class PracticePrompt(BaseModel):
    text: str = Field(min_length=1)
    target_hanzi: list[str] = Field(default_factory=list)


class PracticeSet(BaseModel):
    prompts: list[PracticePrompt] = Field(min_length=3, max_length=5)


class PracticeGrade(BaseModel):
    correct: bool
    corrected_sentence: str | None = None
    mistake_category: MistakeCategory | None = None
    note: str = ""


class MemoryItem(BaseModel):
    kind: MemoryKind = "fact"
    content: str = Field(min_length=1)
    importance: int = Field(default=3, ge=1, le=5)


class MistakeItem(BaseModel):
    category: MistakeCategory
    example: str = ""
    correction: str = ""


class SessionExtraction(BaseModel):
    summary: str = ""
    memories: list[MemoryItem] = Field(default_factory=list)
    mistakes: list[MistakeItem] = Field(default_factory=list)


class IdleLineOut(BaseModel):
    text: str = Field(min_length=1)
    expression: Expression = "neutral"


class IdleBatch(BaseModel):
    lines: list[IdleLineOut] = Field(min_length=1)


class ChatSummary(BaseModel):
    summary: str = ""
    corrections: list[Correction] = Field(default_factory=list)


class ReaderText(BaseModel):
    title: str = ""
    text: str = Field(min_length=1)


class ExtractedWord(BaseModel):
    hanzi: str = Field(min_length=1)
    pinyin: str = ""
    english: str = ""


class ExtractedWords(BaseModel):
    words: list[ExtractedWord] = Field(default_factory=list)


class WordRow(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: int
    hanzi: str
    traditional: str | None = None
    pinyin: str
    pinyin_numbered: str | None = None
    meanings: list[str] = Field(default_factory=list)
    hsk_band: int | None = None
    frequency_rank: int | None = None
    source: str = ""
    pos: list[str] = Field(default_factory=list)
    example_zh: str | None = None
    example_en: str | None = None
    created_at: datetime | None = None
