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


def test_complete_passes_prompt_and_images_to_transport():
    captured = {}

    def fake_complete(prompt, images):
        captured["prompt"] = prompt
        captured["n_images"] = len(images)
        return "some text"

    client = VLMClient(complete_fn=fake_complete)
    out = client.complete("describe this", [b"img1", b"img2"])

    assert out == "some text"
    assert captured["prompt"] == "describe this"
    assert captured["n_images"] == 2


def test_complete_defaults_images_to_empty_list():
    seen = {}

    def fake_complete(prompt, images):
        seen["images"] = images
        return "x"

    VLMClient(complete_fn=fake_complete).complete("text only")
    assert seen["images"] == []
