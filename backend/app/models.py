from typing import Any, Literal

from pydantic import BaseModel

ParamType = Literal["float", "int", "enum", "bool"]


class TemplateParam(BaseModel):
    name: str
    type: ParamType
    default: Any
    description: str
    min: float | None = None
    max: float | None = None
    options: list[str] | None = None


class Template(BaseModel):
    style_id: str
    version: int
    prompt_text: str
    params: list[TemplateParam] = []
    preserve: list[str] = []
