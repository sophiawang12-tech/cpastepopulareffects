"""VLM 质量评分：看原图 + 复刻图，量化「复刻得像不像」。

绝对多维打分：总分 + 各维度分数与点评。用视觉 VLM，一次看两张图。
"""

from app.clients.vlm_client import VLMClient, extract_json
from app.models import Recipe

SCORE_PROMPT = (
    "你是复刻质量评审。目标玩法：「{name}」——{description}。\n"
    "下面给你两张图：第一张是用户原图，第二张是套用该玩法后的复刻图。\n"
    "请评估复刻质量，只输出一个 JSON 对象，形如："
    '{{"total": int(0-100), "dimensions": [{{"name": str, "score": int(0-100), '
    '"comment": str}}], "comment": str}}。\n'
    "dimensions 固定评这四个（name 用中文）：风格相似度、主体保真度、画面质量、"
    "指令契合度。comment 为总体中文点评，一两句、点出问题或亮点。total 是综合分。"
)


class Scorer:
    def __init__(self, vlm: VLMClient):
        self._vlm = vlm

    def score(self, recipe: Recipe, input_image: bytes, output_image: bytes) -> dict:
        prompt = SCORE_PROMPT.format(
            name=recipe.name or recipe.style_id,
            description=recipe.description or "（无描述）",
        )
        raw = self._vlm.complete(prompt, [input_image, output_image])
        data = extract_json(raw)
        return {
            "total": int(data.get("total", 0)),
            "dimensions": data.get("dimensions", []),
            "comment": data.get("comment", ""),
        }
