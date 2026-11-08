"""The JSON contract between laoshi and the LLM, validated with Pydantic."""

import json
import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

MAX_CORRECTIONS = 2
MAX_NEW_WORDS = 5
_HAN = re.compile(r"[㐀-鿿豈-﫿]")
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class ContractError(ValueError):
    """The LLM output is not valid JSON for the contract."""


class Correction(BaseModel):
    said: str = Field(min_length=1)
    better: str = Field(min_length=1)
    why: str = ""

    @field_validator("said", "better", "why", mode="before")
    @classmethod
    def _strip(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


class NewWord(BaseModel):
    hanzi: str
    pinyin: str = ""
    english: str = ""

    @field_validator("hanzi", "pinyin", "english", mode="before")
    @classmethod
    def _strip(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v


class TutorReply(BaseModel):
    reply_hanzi: str = Field(min_length=1)
    reply_pinyin: str = ""
    reply_english: str = ""
    corrections: list[Correction] = Field(default_factory=list)
    new_words: list[NewWord] = Field(default_factory=list)

    @field_validator("reply_hanzi", "reply_pinyin", "reply_english", mode="before")
    @classmethod
    def _strip(cls, v: Any) -> Any:
        return v.strip() if isinstance(v, str) else v

    @field_validator("reply_hanzi")
    @classmethod
    def _has_chinese(cls, v: str) -> str:
        if not _HAN.search(v):
            raise ValueError("reply_hanzi must contain Chinese characters")
        return v

    @field_validator("corrections", mode="before")
    @classmethod
    def _cap_corrections(cls, v: Any) -> Any:
        # The prompt asks for at most two; extra ones are dropped, not an error.
        if v is None:
            return []
        return v[:MAX_CORRECTIONS] if isinstance(v, list) else v

    @field_validator("new_words", mode="before")
    @classmethod
    def _clean_new_words(cls, v: Any) -> Any:
        # Keep only well-formed entries with real hanzi; a bad entry should not fail the turn.
        if v is None:
            return []
        if not isinstance(v, list):
            return v
        good = [w for w in v if isinstance(w, dict) and isinstance(w.get("hanzi"), str)
                and _HAN.search(w["hanzi"])]
        return good[:MAX_NEW_WORDS]

    def to_history_json(self) -> str:
        """Deterministic JSON, used as the assistant message in later prompts."""
        return json.dumps(self.model_dump(), ensure_ascii=False, separators=(",", ":"))


def parse_reply(text: str) -> TutorReply:
    raw = (text or "").strip()
    if not raw:
        raise ContractError("empty response")
    raw = _FENCE.sub("", raw).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start == -1 or end <= start:
        raise ContractError("no JSON object found")
    try:
        data = json.loads(raw[start:end + 1])
    except json.JSONDecodeError as e:
        raise ContractError(f"invalid JSON: {e.msg}") from e
    if not isinstance(data, dict):
        raise ContractError("JSON is not an object")
    try:
        return TutorReply.model_validate(data)
    except ValidationError as e:
        problems = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
        raise ContractError(problems) from e
