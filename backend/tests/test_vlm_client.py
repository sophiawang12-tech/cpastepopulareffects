import json

import pytest

from app.clients.vlm_client import VLMClient, extract_json


def test_extract_json_from_fenced_block():
    raw = 'Here you go:\n```json\n{"a": 1}\n```\ndone'
    assert extract_json(raw) == {"a": 1}


def test_extract_json_from_bare_object():
    assert extract_json('{"b": 2}') == {"b": 2}


def test_extract_json_raises_on_none():
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_parse_template_calls_transport_with_images():
    captured = {}

    def fake_complete(prompt, images):
        captured["prompt"] = prompt
        captured["n_images"] = len(images)
        return json.dumps({
            "prompt_text": "green ascii on black",
            "params": [], "preserve": ["pose"],
        })

    client = VLMClient(complete_fn=fake_complete)
    result = client.parse_template([b"img1", b"img2"])

    assert captured["n_images"] == 2
    assert result["preserve"] == ["pose"]
    assert "prompt_text" in result
