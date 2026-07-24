"""效果预设优化器：依据当前效果预设 + 累计评分 + 用户诉求，产出一份改进版效果预设候选。

纯文本 LLM 调用（不涉图），产出与解析同构的效果预设 JSON，且必须保持占位符契约。
"""

from app.clients.vlm_client import VLMClient, extract_json
from app.models import Recipe

OPTIMIZE_PROMPT = (
    "你是效果预设优化助手。下面是一份图像玩法「效果预设」的当前版本、它的累计质量评分反馈，"
    "以及用户想要的改进方向。请产出一份**改进后的效果预设**。\n\n"
    "只输出一个 JSON 对象，形状与输入效果预设完全一致："
    '{{"name","type","description","key_attributes":[...],"prompt_text",'
    '"params":[{{"name","type","default","description","min?","max?","options?"}}],'
    '"preserve":[...]}}。\n'
    "硬性约束：param 的 name 必须是 ASCII snake_case，prompt_text 必须用 {{name}} "
    "占位符引用每个 param（例如 {{stretch_path}}，不能用方括号）；name/description "
    "用中文。在保持该玩法本质的前提下，针对『改进方向』与『评分短板』做有意义的调整"
    "（可改写 prompt_text、增删或调整 params 的默认值/取值范围）。\n\n"
    "=== 当前效果预设 ===\n{current}\n\n"
    "=== 累计评分反馈 ===\n{scores}\n\n"
    "=== 用户改进方向 ===\n{goal}\n"
)


class Optimizer:
    def __init__(self, vlm: VLMClient):
        self._vlm = vlm

    def propose(self, current: Recipe, goal: str, score_summary: str) -> dict:
        prompt = OPTIMIZE_PROMPT.format(
            current=current.model_dump_json(exclude={"style_id", "version"}),
            scores=score_summary or "（暂无评分）",
            goal=goal or "（未指定，做通用质量优化）",
        )
        return extract_json(self._vlm.complete(prompt, []))
