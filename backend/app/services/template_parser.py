from app.clients.vlm_client import VLMClient, extract_json
from app.models import Recipe

UNDERSTAND_PROMPT = (
    "You are given reference images that all share ONE visual style/effect "
    "(玩法/特效). Analyze the style in detail so it can be reproduced: the "
    "technique, palette, texture/linework, composition, and — importantly — "
    "which parts of the original subject are preserved (face structure, pose, "
    "layout) vs. transformed. Also call out the knobs a user might want to "
    "adjust (e.g. density, color, intensity). Write a thorough natural-language "
    "analysis; do NOT output JSON yet."
)

DISTILL_PROMPT = (
    "Turn the following style analysis into a reusable recipe (效果预设). Respond "
    "with ONLY a JSON object of the exact shape: "
    '{"name": str, "type": str, "description": str, "key_attributes": [str], '
    '"prompt_text": str, "params": [{"name","type","default","description",'
    '"min?","max?","options?"}], "preserve": [str]}. '
    "name/description/key_attributes should be in Chinese and user-facing "
    '(e.g. name="像素拉伸", description="把主体拖尾拉成水平色带"). type is a short '
    'style category label (e.g. "slit-scan"). Params\' type is one of '
    "float|int|enum|bool|str.\n"
    "CRITICAL placeholder contract — get this exactly right:\n"
    '  • Each param\'s "name" MUST be a short ASCII snake_case identifier '
    '(e.g. "stretch_path", "band_density") — NEVER Chinese, NEVER spaces.\n'
    "  • Put the human-readable Chinese label in that param's \"description\".\n"
    "  • prompt_text MUST reference every param with a curly-brace placeholder "
    'written EXACTLY as {name}. Use {stretch_path}, NOT [stretch_path] or '
    "(stretch_path). Every {placeholder} in prompt_text must correspond to a "
    "param whose name equals it, and every param must appear as {name} in "
    "prompt_text.\n"
    'Example: params include {"name":"stretch_path","type":"enum","default":'
    '"horizontal","description":"拉伸方向","options":["horizontal","vertical"]} '
    'and prompt_text = "Stretch the subject along a {stretch_path} path...".\n'
    "preserve lists subject semantics that must survive the edit."
    "\n\n=== STYLE ANALYSIS ===\n"
)


class TemplateParser:
    """两段式反解：看图理解 (understander) → 蒸馏结构化 recipe (distiller)。

    两个阶段都是 VLMClient，可指向不同模型：understander 需要视觉能力，
    distiller 只做文本→JSON（未来可换成 Claude 以提升结构化质量）。
    """

    def __init__(self, understander: VLMClient, distiller: VLMClient):
        self._understander = understander
        self._distiller = distiller

    def parse(self, style_id: str, reference_images: list[bytes]) -> Recipe:
        if not reference_images:
            raise ValueError("reference_images must not be empty")

        analysis = self._understander.complete(UNDERSTAND_PROMPT, reference_images)
        raw = self._distiller.complete(DISTILL_PROMPT + analysis, [])
        data = extract_json(raw)

        return Recipe(
            style_id=style_id,
            version=1,
            name=data.get("name", ""),
            type=data.get("type", ""),
            description=data.get("description", ""),
            key_attributes=data.get("key_attributes", []),
            prompt_text=data.get("prompt_text", ""),
            params=data.get("params", []),
            preserve=data.get("preserve", []),
        )
