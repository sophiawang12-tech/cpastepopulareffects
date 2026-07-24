"""复刻服务：把解析出的模板（含可调参数）套到用户输入图上，生成复刻结果。"""

from app.clients.imageedit_client import ImageEditClient
from app.models import Recipe


class _SafeDict(dict):
    """format_map 用：缺失的占位符原样保留，避免 KeyError 崩掉整个复刻任务。"""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def fill_prompt(recipe: Recipe, overrides: dict | None = None) -> str:
    """用参数默认值（可被 overrides 覆盖）填充 prompt_text 里的 {name} 占位符。

    未匹配的占位符原样保留、多余的参数忽略——都不报错，保证复刻不因模型
    产出的占位符不规范而整个失败。
    """
    values = {p.name: p.default for p in recipe.params}
    if overrides:
        values.update(overrides)
    return recipe.prompt_text.format_map(_SafeDict(values))


class Reproducer:
    def __init__(self, editor: ImageEditClient):
        self._editor = editor

    def reproduce(
        self,
        recipe: Recipe,
        image: bytes,
        overrides: dict | None = None,
        preserve: list[str] | None = None,
        instruction: str | None = None,
    ) -> bytes:
        # 二次编辑：instruction 直接作为编辑指令（在上一版结果图上自由微调）；
        # 否则走效果预设 prompt_text 的参数填充。
        prompt = instruction if instruction else fill_prompt(recipe, overrides)
        if preserve:
            prompt += (
                "\nPreserve these aspects of the original image: "
                + ", ".join(preserve)
                + "."
            )
        return self._editor.edit(image, prompt, overrides or {})
