import json

from app.clients.vlm_client import VLMClient
from app.models import Recipe, RecipeParam
from app.services.optimizer import Optimizer


def test_optimizer_proposes_recipe_using_goal_and_scores():
    seen = {}

    def complete(prompt, images):
        seen["prompt"] = prompt
        seen["n_images"] = len(images)
        return json.dumps({
            "name": "像素拉伸+", "type": "slit-scan", "description": "更夸张",
            "key_attributes": ["更强拉伸"], "prompt_text": "stretch {dir} hard",
            "params": [{"name": "dir", "type": "enum", "default": "h",
                        "options": ["h", "v"], "description": "方向"}],
            "preserve": ["主体"],
        })

    cur = Recipe(
        style_id="s", version=1, name="像素拉伸", prompt_text="stretch {dir}",
        params=[RecipeParam(name="dir", type="enum", default="h",
                            options=["h", "v"], description="方向")],
    )
    out = Optimizer(VLMClient(complete_fn=complete)).propose(
        cur, goal="再夸张些", score_summary="平均 80/100"
    )

    assert out["name"] == "像素拉伸+"
    assert seen["n_images"] == 0  # 纯文本，不涉图
    assert "再夸张些" in seen["prompt"]
    assert "平均 80/100" in seen["prompt"]
