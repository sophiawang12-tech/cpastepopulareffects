import json
import re
from typing import Callable

CompleteFn = Callable[[str, list[bytes]], str]

_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BARE = re.compile(r"\{.*\}", re.DOTALL)


def extract_json(raw: str) -> dict:
    m = _FENCE.search(raw) or _BARE.search(raw)
    if not m:
        raise ValueError(f"no JSON object found in VLM output: {raw!r}")
    return json.loads(m.group(1) if m.re is _FENCE else m.group(0))


class VLMClient:
    """薄封装：把一次「(提示词, 图片) → 文本」的模型调用抽象出来。

    complete_fn 是可注入的 transport（真实走 Gemini/Claude，测试走 fake）。
    同一个 VLMClient 既可用于看图理解（传图），也可用于纯文本蒸馏（不传图）。
    """

    def __init__(self, complete_fn: CompleteFn):
        self._complete = complete_fn

    def complete(self, prompt: str, images: list[bytes] | None = None) -> str:
        return self._complete(prompt, images or [])
