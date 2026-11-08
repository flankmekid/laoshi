import json

from app.llm.base import LLMError, LLMResponse


def reply(hanzi="你好!你今天怎么样?", **kw) -> str:
    data = {"reply_hanzi": hanzi, "reply_pinyin": "nǐ hǎo! nǐ jīntiān zěnmeyàng?",
            "reply_english": "Hello! How are you today?", "corrections": [], "new_words": []}
    data.update(kw)
    return json.dumps(data, ensure_ascii=False)


class FakeLLM:
    """Returns scripted outputs in order; repeats the last one when the script runs out.
    A script item that is an Exception is raised instead."""

    name = "fake"
    default_model = "fake-model"

    def __init__(self, *outputs):
        self.outputs = list(outputs) or [reply()]
        self.calls: list[dict] = []

    async def chat(self, messages, *, model=None, json_mode=True, max_tokens=1024):
        self.calls.append({"messages": messages, "model": model})
        out = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(out, Exception):
            raise out
        return LLMResponse(text=out, model=model or self.default_model, input_tokens=100,
                           cached_tokens=60, output_tokens=20, cost_usd=0.0001)

    async def aclose(self):
        pass


__all__ = ["FakeLLM", "LLMError", "reply"]
