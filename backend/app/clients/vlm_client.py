import json
import re
from typing import Callable

CompleteFn = Callable[[str, list[bytes]], str]

_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BARE = re.compile(r"\{.*\}", re.DOTALL)

PARSE_INSTRUCTION = (
    "You are given reference images of a single visual style. "
    "Reverse-engineer a reusable template. Respond with ONLY a JSON object: "
    '{"prompt_text": str, "params": [{"name","type","default","description",'
    '"min?","max?","options?"}], "preserve": [str]}. '
    "params are user-adjustable knobs of the style; preserve lists subject "
    "semantics that must survive the edit (e.g. face structure, pose)."
)


def extract_json(raw: str) -> dict:
    m = _FENCE.search(raw) or _BARE.search(raw)
    if not m:
        raise ValueError(f"no JSON object found in VLM output: {raw!r}")
    return json.loads(m.group(1) if m.re is _FENCE else m.group(0))


class VLMClient:
    def __init__(self, complete_fn: CompleteFn):
        self._complete = complete_fn

    def parse_template(self, reference_images: list[bytes]) -> dict:
        raw = self._complete(PARSE_INSTRUCTION, reference_images)
        return extract_json(raw)
