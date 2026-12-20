from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.services.srs import DEFAULT_LEARNING_STEPS, normalize_learning_steps

_EXPRESSION_ALIASES = {
    "gentle": "gentle_disappointed",
    "disappointed": "gentle_disappointed",
    "gentle_disappoint": "gentle_disappointed",
    "gentle_disapointed": "gentle_disappointed",
}


def _normalize_expression(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    cleaned = value.strip().lower().replace(" ", "_").replace("-", "_")
    cleaned = cleaned.strip(".,!?:;\"'")
    return _EXPRESSION_ALIASES.get(cleaned, cleaned)


Expression = Annotated[
    Literal["neutral", "happy", "thinking", "surprised", "proud", "gentle_disappointed"],
    BeforeValidator(_normalize_expression),
]
MistakeCategory = Literal["tone", "measure_word", "word_order", "vocab", "grammar"]
MemoryKind = Literal["fact", "preference", "mistake_pattern", "event"]
SessionKind = Literal["review", "chat", "reader", "test"]
AddedFrom = Literal["review", "chat", "reader", "pdf", "placement"]
Skill = Literal[
    "recognition", "meaning", "listening", "pronunciation", "production", "context", "handwriting"
]
SkillFocus = Literal["listening", "pronunciation", "production", "context", "handwriting", "meaning"]
CorrectionStrictness = Literal["inline", "summary"]
ThemePreference = Literal["light", "dark", "system"]
TranslationPreference = Literal["auto", "always", "tap", "off"]
OnboardingStep = Literal[
    "theme", "profile", "placement", "style", "laoshi", "goal", "finish", "done"
]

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
    learning_steps: str = DEFAULT_LEARNING_STEPS
    voice_enabled: bool = False
    stt_provider: str = "local"
    tts_provider: str = "local"
    llm_model: str | None = None
    autoplay_word_on_reveal: bool = True
    theme: ThemePreference = "system"
    translations: TranslationPreference = "auto"
    onboarding_step: OnboardingStep = "theme"
    onboarding_completed: bool = False
    placement_band: int = Field(default=0, ge=0, le=MAX_BAND)

    chat_words_per_day: int = Field(default=3, ge=0, le=20)
    skill_focus: list[SkillFocus] = Field(default_factory=list, max_length=6)
    pinyin: Literal["all", "new", "tap"] = "all"
    script: Literal["simplified", "traditional"] = "simplified"
    ui_immersion: Literal["off", "partial", "full"] = "off"
    familiarity: Literal["reserved", "friendly", "playful"] = "friendly"
    memory_enabled: bool = True
    teacher_messages: bool = True
    web_lookup: bool = True
    outfit: Literal[
        "calligraphy", "moonlight", "rain", "winter", "festival", "hanfu", "weekend"
    ] = "calligraphy"
    desk: Literal[
        "none", "persimmons", "gaiwan", "brushpot", "steamer", "bonsai",
        "vase", "thermos", "goldfish", "tiger", "go",
    ] = "none"
    wall: Literal[
        "none", "knot", "fan", "lanterns", "calligraphy", "kite", "landscape"
    ] = "none"
    frame: Literal[
        "none", "clouds", "bamboo", "koi", "plum", "lattice", "moon"
    ] = "none"
    room: Literal["auto", "overcast", "morning", "sunset", "rainNight", "winter"] = "overcast"

    @field_validator("learning_steps")
    @classmethod
    def valid_learning_steps(cls, value: str) -> str:
        try:
            return normalize_learning_steps(value)
        except ValueError as e:
            raise ValueError(str(e)) from e


DEFAULT_SETTINGS = UserSettings().model_dump()


class CharacterIn(BaseModel):
    name: str = Field(default="林月", min_length=1, max_length=60)
    personality: str = Field(default="", max_length=2000)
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
    # Sent by V2 clients so a retry or a second device cannot grade the card twice.
    event_id: UUID | None = None
    version: int | None = Field(default=None, ge=0)
    occurred_at: AwareDatetime | None = None


class AttemptIn(BaseModel):
    """One skill attempt or exposure. Only an unaided attempt may carry a rating."""

    skill: Skill
    source: Literal["review", "practice", "lookup", "ink", "lesson", "reader"]
    result: Literal["success", "partial", "fail", "exposure", "uncertain"]
    assistance: Literal["none", "hint", "translation", "trace", "lookup"] = "none"
    word_id: int | None = None
    hanzi: str | None = Field(default=None, min_length=1, max_length=20)
    character: str | None = Field(default=None, min_length=1, max_length=1)
    rating: int | None = Field(default=None, ge=1, le=4)
    version: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0, le=3_600_000)
    session_id: UUID | None = None
    context: str = Field(default="", max_length=300)

    @model_validator(mode="after")
    def consistent(self) -> "AttemptIn":
        if self.rating is not None and self.assistance != "none":
            raise ValueError("an assisted attempt cannot be graded")
        if self.skill == "handwriting" and not self.character:
            raise ValueError("handwriting needs a character")
        if self.skill != "handwriting" and self.word_id is None and not self.hanzi:
            raise ValueError("this skill needs a word")
        return self


class OfflineReview(BaseModel):
    user_word_id: int
    rating: int = Field(ge=1, le=4)
    version: int | None = Field(default=None, ge=0)
    duration_ms: int | None = Field(default=None, ge=0, le=3_600_000)


class LessonStepIn(BaseModel):
    lesson_id: str = Field(min_length=1, max_length=60)
    step: int = Field(ge=0, le=100)
    step_id: str | None = Field(default=None, min_length=1, max_length=40)
    status: Literal["started", "skipped", "complete"] = "started"
    results: dict[str, bool] = Field(default_factory=dict, max_length=100)


class InkPieceIn(BaseModel):
    id: UUID
    mode: Literal["trace", "recall", "free"]
    text: str = Field(default="", max_length=40)
    strokes: list[list[tuple[float, float, float]]] = Field(min_length=1, max_length=600)
    settings: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def bounded(self) -> "InkPieceIn":
        if sum(len(stroke) for stroke in self.strokes) > 40_000:
            raise ValueError("this piece is too large to save")
        return self


class NotebookIn(BaseModel):
    id: UUID | None = None
    kind: Literal["word", "sentence", "song", "reading", "note"]
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(default="", max_length=20_000)
    word_id: int | None = None
    session_id: UUID | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class NotebookPatch(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=20_000)


class SuggestionDecision(BaseModel):
    action: Literal["approve", "skip", "undo"]


class MemoryPatch(BaseModel):
    content: str | None = Field(default=None, min_length=1, max_length=2000)
    approve: bool = False


class ChatStartIn(BaseModel):
    """Start a free chat. The first message is the learner's own and arrives as a turn."""

    id: UUID
    character_id: UUID | None = None


class TurnIn(BaseModel):
    turn_id: UUID
    text: str = Field(default="", max_length=4000)
    image_ids: list[UUID] = Field(default_factory=list, max_length=4)

    @model_validator(mode="after")
    def not_empty(self) -> "TurnIn":
        if not self.text.strip() and not self.image_ids:
            raise ValueError("write something or attach an image")
        return self


class AnalyzeIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class DeckItem(BaseModel):
    word_id: int | None = None
    hanzi: str | None = Field(default=None, min_length=1, max_length=20)
    pinyin: str | None = None
    meanings: list[str] | None = None


class DeckAddIn(BaseModel):
    items: list[DeckItem] = Field(min_length=1, max_length=200)
    added_from: AddedFrom = "review"


class SyncEvent(BaseModel):
    """An event from the device outbox. ``event_id`` makes every retry safe."""

    event_id: UUID
    occurred_at: AwareDatetime
    review: OfflineReview | None = None
    attempt: AttemptIn | None = None
    lesson: LessonStepIn | None = None
    ink: InkPieceIn | None = None
    notebook: NotebookIn | None = None
    deck: DeckAddIn | None = None

    @model_validator(mode="after")
    def one_payload(self) -> "SyncEvent":
        given = [self.review, self.attempt, self.lesson, self.ink, self.notebook, self.deck]
        if sum(item is not None for item in given) != 1:
            raise ValueError("an event carries exactly one payload")
        return self


class SyncIn(BaseModel):
    # Parsed one by one, so a single bad event cannot block the rest of the outbox.
    events: list[dict[str, Any]] = Field(min_length=1, max_length=100)


class RoleplayIn(BaseModel):
    lesson_id: str | None = Field(default=None, min_length=1, max_length=60)
    topic: str = Field(default="", max_length=300)
    category: str | None = Field(default=None, max_length=40)


class SessionPatch(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class PracticeAnswerIn(BaseModel):
    index: int = Field(ge=0, le=10)
    answer: str = Field(min_length=1, max_length=2000)


class TestCreateIn(BaseModel):
    band: int = Field(ge=1, le=MAX_BAND)
    kind: Literal["band"] = "band"


class TestSubmitIn(BaseModel):
    answers: list[int | str | None]


class PlacementAnswerIn(BaseModel):
    answer: int = Field(ge=0, le=20)


class ReaderIn(BaseModel):
    topic: str = Field(default="daily life", min_length=1, max_length=200)
    length: Literal["short", "medium"] = "short"


class TtsIn(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    voice_id: str | None = None
    provider: str | None = None


# --- LLM response contracts -------------------------------------------------


class Correction(BaseModel):
    original: str = ""
    corrected: str
    category: Annotated[
        MistakeCategory | None, BeforeValidator(lambda value: value or None)
    ] = None
    note: str = ""


class Tip(BaseModel):
    """An optional, more natural phrasing of something that was already correct."""

    text: str = Field(min_length=1, max_length=300)
    note: str = Field(default="", max_length=300)


class ChatPhrase(BaseModel):
    """One streamed line of a reply."""

    b: int = Field(default=1, ge=1, le=4)
    t: str = Field(min_length=1, max_length=800)
    en: str = Field(default="", max_length=1200)
    src: list[int] = Field(default_factory=list, max_length=8)


class ChatDone(BaseModel):
    """The last streamed line."""

    done: Literal[True]
    expression: Expression = "neutral"
    corrections: list[Correction] = Field(default_factory=list)
    tips: list[Tip] = Field(default_factory=list)


class SearchPlan(BaseModel):
    search: bool = False
    query: str = Field(default="", max_length=200)


class RollingSummary(BaseModel):
    summary: str = Field(min_length=1, max_length=4000)


class ChatReply(BaseModel):
    reply: str = Field(min_length=1)
    translation: str = ""
    expression: Expression = "neutral"
    corrections: list[Correction] = Field(default_factory=list)


class ChatTitle(BaseModel):
    title: str = Field(min_length=1, max_length=120)


class ScenarioDraft(BaseModel):
    setting: str = Field(min_length=1, max_length=180)
    laoshi_role: str = Field(min_length=1, max_length=80)
    user_role: str = Field(min_length=1, max_length=80)
    goal: str = Field(min_length=1, max_length=240)
    key_words: list[str] = Field(default_factory=list, max_length=10)
    hsk_band: int = Field(default=1, ge=1, le=MAX_BAND)


class ScenarioBatch(BaseModel):
    scenarios: list[ScenarioDraft] = Field(min_length=1, max_length=12)


class PracticePrompt(BaseModel):
    kind: Literal["translate", "reply", "gap", "sentence"] = "sentence"
    text: str = ""
    clue: str = ""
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
    sources: list[int] = Field(default_factory=list)
    sensitive: bool = False


class MistakeItem(BaseModel):
    category: MistakeCategory
    example: str = ""
    correction: str = ""
    source: int | None = None


class SessionExtraction(BaseModel):
    summary: str = ""
    memories: list[MemoryItem] = Field(default_factory=list)
    mistakes: list[MistakeItem] = Field(default_factory=list)


class IdleLineOut(BaseModel):
    text: str = Field(min_length=1)
    translation: str = ""
    expression: Expression = "neutral"


class IdleBatch(BaseModel):
    lines: list[IdleLineOut] = Field(min_length=1)


class ChatSummary(BaseModel):
    summary: str = ""
    corrections: list[Correction] = Field(default_factory=list)


class ReaderText(BaseModel):
    title: str = ""
    text: str = Field(min_length=1)


class SentencePart(BaseModel):
    text: str
    role: str = ""
    note: str = ""


class SentenceBreakdown(BaseModel):
    translation: str = Field(min_length=1)
    parts: list[SentencePart] = Field(default_factory=list, max_length=20)
    pattern: str = ""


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
