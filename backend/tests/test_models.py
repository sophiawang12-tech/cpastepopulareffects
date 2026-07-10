import pytest
from pydantic import ValidationError

from app.models import Template, TemplateParam


def test_param_float_with_range():
    p = TemplateParam(
        name="char_density", type="float", default=0.7, min=0.0, max=1.0,
        description="ASCII 字符密度",
    )
    assert p.default == 0.7
    assert p.min == 0.0


def test_param_enum_requires_options():
    p = TemplateParam(
        name="palette", type="enum", default="green-on-black",
        options=["green-on-black", "amber"], description="配色",
    )
    assert "amber" in p.options


def test_template_holds_params_and_preserve():
    t = Template(
        style_id="ascii",
        version=1,
        prompt_text="Render subject as green ASCII art on black.",
        params=[TemplateParam(name="char_density", type="float", default=0.7,
                              min=0.0, max=1.0, description="密度")],
        preserve=["face structure", "pose"],
    )
    assert t.version == 1
    assert t.params[0].name == "char_density"
    assert "pose" in t.preserve


def test_template_rejects_unknown_param_type():
    with pytest.raises(ValidationError):
        TemplateParam(name="x", type="matrix", default=1, description="bad")
