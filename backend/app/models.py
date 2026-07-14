from typing import Any, Literal

from pydantic import BaseModel

ParamType = Literal["float", "int", "enum", "bool", "str"]


class RecipeParam(BaseModel):
    name: str
    type: ParamType
    default: Any
    description: str
    min: float | None = None
    max: float | None = None
    options: list[str] | None = None


class Recipe(BaseModel):
    style_id: str
    version: int
    name: str = ""
    type: str = ""
    description: str = ""
    key_attributes: list[str] = []
    prompt_text: str = ""
    params: list[RecipeParam] = []
    preserve: list[str] = []
