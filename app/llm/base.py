"""Provider-neutral LLM interface."""

from dataclasses import dataclass
from typing import Any, Protocol


class LLMError(RuntimeError):
    """The provider could not be reached or returned an error."""


@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int = 0     # all prompt tokens (cached + uncached)
    cached_tokens: int = 0    # prompt tokens served from the provider's cache
    output_tokens: int = 0
    cost_usd: float = 0.0


Message = dict[str, Any]  # OpenAI-style {"role": ..., "content": ...}


class LLMProvider(Protocol):
    name: str
    default_model: str

    async def chat(self, messages: list[Message], *, model: str | None = None,
                   json_mode: bool = True, max_tokens: int = 1024) -> LLMResponse: ...
