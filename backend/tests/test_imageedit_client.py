from app.clients.imageedit_client import ImageEditClient


def test_edit_passes_through_to_transport():
    captured = {}

    def fake_edit(image, prompt, params):
        captured["image"] = image
        captured["prompt"] = prompt
        captured["params"] = params
        return b"edited-bytes"

    client = ImageEditClient(edit_fn=fake_edit)
    out = client.edit(b"input", "make it ascii", {"char_density": 0.7})

    assert out == b"edited-bytes"
    assert captured["prompt"] == "make it ascii"
    assert captured["params"]["char_density"] == 0.7


def test_edit_defaults_params_to_empty_dict():
    seen = {}

    def fake_edit(image, prompt, params):
        seen["params"] = params
        return b"x"

    ImageEditClient(edit_fn=fake_edit).edit(b"i", "p")
    assert seen["params"] == {}
