import json

import pytest

from app.clients.vlm_client import VLMClient
from app.models import Template
from app.services.template_parser import TemplateParser


def _client_returning(payload: dict) -> VLMClient:
    return VLMClient(complete_fn=lambda prompt, images: json.dumps(payload))


def test_parse_builds_template_with_style_and_version():
    client = _client_returning({
        "prompt_text": "green ascii on black",
        "params": [{"name": "char_density", "type": "float",
                    "default": 0.7, "min": 0.0, "max": 1.0,
                    "description": "密度"}],
        "preserve": ["pose"],
    })
    parser = TemplateParser(vlm=client)

    tmpl = parser.parse(style_id="ascii", reference_images=[b"a", b"b"])

    assert isinstance(tmpl, Template)
    assert tmpl.style_id == "ascii"
    assert tmpl.version == 1
    assert tmpl.params[0].name == "char_density"
    assert tmpl.preserve == ["pose"]


def test_parse_tolerates_missing_optional_fields():
    client = _client_returning({"prompt_text": "just a style"})
    parser = TemplateParser(vlm=client)

    tmpl = parser.parse(style_id="minimal", reference_images=[b"a"])

    assert tmpl.params == []
    assert tmpl.preserve == []


def test_parse_rejects_empty_reference_images():
    parser = TemplateParser(vlm=_client_returning({"prompt_text": "x"}))
    with pytest.raises(ValueError):
        parser.parse(style_id="ascii", reference_images=[])
