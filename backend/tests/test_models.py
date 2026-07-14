import pytest
from pydantic import ValidationError

from app.models import Recipe, RecipeParam


def test_param_float_with_range():
    p = RecipeParam(
        name="char_density", type="float", default=0.7, min=0.0, max=1.0,
        description="ASCII 字符密度",
    )
    assert p.default == 0.7
    assert p.min == 0.0


def test_param_enum_holds_options():
    p = RecipeParam(
        name="palette", type="enum", default="green-on-black",
        options=["green-on-black", "amber"], description="配色",
    )
    assert "amber" in p.options


def test_recipe_has_descriptive_fields_with_defaults():
    r = Recipe(style_id="ascii", version=1, prompt_text="p")
    assert r.name == "" and r.type == "" and r.description == ""
    assert r.key_attributes == [] and r.params == [] and r.preserve == []


def test_recipe_holds_all_fields():
    r = Recipe(style_id="px", version=1, name="像素拉伸", type="slit-scan",
               description="把主体拖尾拉成水平色带", key_attributes=["水平拉伸", "保主体"],
               prompt_text="stretch {dir}",
               params=[RecipeParam(name="dir", type="enum", default="h",
                                   options=["h", "v"], description="方向")],
               preserve=["主体结构"])
    assert r.name == "像素拉伸" and r.key_attributes[0] == "水平拉伸"


def test_recipe_rejects_unknown_param_type():
    with pytest.raises(ValidationError):
        RecipeParam(name="x", type="matrix", default=1, description="bad")
