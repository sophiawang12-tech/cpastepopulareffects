import json

from app.clients.vlm_client import VLMClient
from app.models import Recipe
from app.services.scorer import Scorer


def test_scorer_returns_normalized_score_and_sees_both_images():
    seen = {}

    def complete(prompt, images):
        seen["n_images"] = len(images)
        seen["prompt"] = prompt
        return json.dumps({
            "total": 82,
            "dimensions": [{"name": "风格相似度", "score": 85, "comment": "接近"}],
            "comment": "整体不错",
        })

    vlm = VLMClient(complete_fn=complete)
    recipe = Recipe(style_id="s", version=1, name="像素拉伸", description="拖尾色带")

    out = Scorer(vlm).score(recipe, b"INPUT", b"OUTPUT")

    assert out["total"] == 82
    assert out["dimensions"][0]["name"] == "风格相似度"
    assert out["comment"] == "整体不错"
    assert seen["n_images"] == 2
    assert "像素拉伸" in seen["prompt"]


def test_scorer_defaults_missing_fields():
    vlm = VLMClient(complete_fn=lambda p, i: json.dumps({"total": 50}))
    out = Scorer(vlm).score(Recipe(style_id="s", version=1), b"a", b"b")
    assert out["total"] == 50
    assert out["dimensions"] == []
    assert out["comment"] == ""
