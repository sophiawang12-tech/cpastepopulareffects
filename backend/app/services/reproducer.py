"""复刻服务：把解析出的模板（含可调参数）套到用户输入图上，生成复刻结果。"""

from app.clients.imageedit_client import ImageEditClient
from app.models import Recipe


def fill_prompt(recipe: Recipe, overrides: dict | None = None) -> str:
    """用参数默认值（可被 overrides 覆盖）填充 prompt_text 里的占位符。"""
    values = {p.name: p.default for p in recipe.params}
    if overrides:
        values.update(overrides)
    return recipe.prompt_text.format(**values)


class Reproducer:
    def __init__(self, editor: ImageEditClient):
        self._editor = editor

    def reproduce(
        self,
        recipe: Recipe,
        image: bytes,
        overrides: dict | None = None,
        preserve: list[str] | None = None,
    ) -> bytes:
        prompt = fill_prompt(recipe, overrides)
        if preserve:
            prompt += (
                "\nPreserve these aspects of the original image: "
                + ", ".join(preserve)
                + "."
            )
        return self._editor.edit(image, prompt, overrides or {})
