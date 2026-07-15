from app.clients.imageedit_client import ImageEditClient
from app.models import Recipe, RecipeParam
from app.services.reproducer import Reproducer, fill_prompt


def _recipe():
    return Recipe(
        style_id="s", version=1, prompt_text="do {a} and {b}",
        params=[
            RecipeParam(name="a", type="enum", default="x", options=["x", "y"], description=""),
            RecipeParam(name="b", type="float", default=0.5, min=0, max=1, description=""),
        ],
    )


def test_fill_prompt_defaults_and_overrides():
    assert fill_prompt(_recipe()) == "do x and 0.5"
    assert fill_prompt(_recipe(), {"a": "y"}) == "do y and 0.5"


def test_fill_prompt_survives_unmatched_placeholder():
    # 模型产出的占位符不在参数里时，原样保留、不崩。
    r = Recipe(style_id="s", version=1, prompt_text="keep {ghost} literal", params=[])
    assert fill_prompt(r) == "keep {ghost} literal"


def test_fill_prompt_ignores_bracket_style_placeholders():
    r = Recipe(style_id="s", version=1, prompt_text="use [subject] as-is", params=[])
    assert fill_prompt(r) == "use [subject] as-is"


def test_reproducer_passes_filled_prompt_to_editor():
    seen = {}

    def edit(img, prompt, params):
        seen["prompt"] = prompt
        return b"out"

    editor = ImageEditClient(edit_fn=edit)
    out = Reproducer(editor).reproduce(_recipe(), b"in", {"a": "y"})
    assert out == b"out" and seen["prompt"] == "do y and 0.5"


def test_reproducer_passes_overrides_as_params():
    seen = {}

    def edit(img, prompt, params):
        seen["image"] = img
        seen["params"] = params
        return b"out"

    editor = ImageEditClient(edit_fn=edit)
    Reproducer(editor).reproduce(_recipe(), b"in", {"a": "y"})
    assert seen["image"] == b"in"
    assert seen["params"] == {"a": "y"}


def test_reproduce_appends_preserve_instruction():
    seen = {}

    def edit(img, prompt, params):
        seen["prompt"] = prompt
        return b"out"

    editor = ImageEditClient(edit_fn=edit)
    Reproducer(editor).reproduce(_recipe(), b"in", {"a": "x"}, preserve=["面部结构"])
    assert "面部结构" in seen["prompt"] and "preserve" in seen["prompt"].lower()


def test_reproduce_without_preserve_has_no_preserve_line():
    seen = {}
    editor = ImageEditClient(edit_fn=lambda i, p, pa: seen.setdefault("p", p) or b"o")
    Reproducer(editor).reproduce(_recipe(), b"in", {"a": "x"})
    assert "preserve" not in seen["p"].lower()


def test_reproduce_uses_instruction_as_prompt_when_given():
    seen = {}
    editor = ImageEditClient(edit_fn=lambda i, p, pa: seen.setdefault("p", p) or b"o")
    Reproducer(editor).reproduce(_recipe(), b"in", instruction="再强调字符盖住褶皱")
    # instruction 直接作为 prompt，绕过配方 prompt_text
    assert seen["p"].startswith("再强调字符盖住褶皱")
    assert "do x" not in seen["p"]
