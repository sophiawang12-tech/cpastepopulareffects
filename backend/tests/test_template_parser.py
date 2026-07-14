import json

import pytest

from app.clients.vlm_client import VLMClient
from app.models import Recipe
from app.services.template_parser import TemplateParser


def _understander(analysis: str) -> VLMClient:
    return VLMClient(complete_fn=lambda prompt, images: analysis)


def _distiller(payload: dict) -> VLMClient:
    return VLMClient(complete_fn=lambda prompt, images: json.dumps(payload))


def test_parse_runs_two_stages_and_builds_template():
    captured = {}

    def understand(prompt, images):
        captured["understand_n_images"] = len(images)
        return "green ascii on black, preserves pose"

    def distill(prompt, images):
        captured["distill_prompt"] = prompt
        captured["distill_n_images"] = len(images)
        return json.dumps({
            "prompt_text": "green ascii on black",
            "params": [{"name": "char_density", "type": "float",
                        "default": 0.7, "min": 0.0, "max": 1.0,
                        "description": "密度"}],
            "preserve": ["pose"],
        })

    parser = TemplateParser(
        understander=VLMClient(complete_fn=understand),
        distiller=VLMClient(complete_fn=distill),
    )

    tmpl = parser.parse(style_id="ascii", reference_images=[b"a", b"b"])

    assert isinstance(tmpl, Recipe)
    assert tmpl.style_id == "ascii"
    assert tmpl.version == 1
    assert tmpl.params[0].name == "char_density"
    assert tmpl.preserve == ["pose"]
    # 阶段一拿到图片，阶段二只吃文本、且拿到了阶段一的分析结果
    assert captured["understand_n_images"] == 2
    assert captured["distill_n_images"] == 0
    assert "green ascii on black, preserves pose" in captured["distill_prompt"]


def test_parse_tolerates_missing_optional_fields():
    parser = TemplateParser(
        understander=_understander("a plain style"),
        distiller=_distiller({"prompt_text": "just a style"}),
    )

    tmpl = parser.parse(style_id="minimal", reference_images=[b"a"])

    assert tmpl.params == []
    assert tmpl.preserve == []


def test_parse_rejects_empty_reference_images():
    parser = TemplateParser(
        understander=_understander("x"),
        distiller=_distiller({"prompt_text": "x"}),
    )
    with pytest.raises(ValueError):
        parser.parse(style_id="ascii", reference_images=[])


def test_parse_fills_descriptive_fields():
    understand = VLMClient(lambda p, i: "analysis text")
    distill = VLMClient(lambda p, i: json.dumps({
        "name": "像素拉伸", "type": "slit-scan",
        "description": "主体拖尾抹成水平色带",
        "key_attributes": ["水平拉伸", "保主体"],
        "prompt_text": "stretch {dir}",
        "params": [], "preserve": ["主体"]}))
    r = TemplateParser(understander=understand, distiller=distill).parse("px", [b"a"])
    assert r.name == "像素拉伸" and r.type == "slit-scan"
    assert r.key_attributes == ["水平拉伸", "保主体"]
