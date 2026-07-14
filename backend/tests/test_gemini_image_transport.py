import pytest

from app.clients.gemini_image_transport import make_gemini_image_transport

PNG = b"\x89PNG\r\n\x1a\n\x00\x00rest"


class _Part:
    def __init__(self, inline_data=None):
        self.inline_data = inline_data


class _InlineData:
    def __init__(self, data):
        self.data = data


class _Content:
    def __init__(self, parts):
        self.parts = parts


class _Candidate:
    def __init__(self, parts):
        self.content = _Content(parts)


class _FakeResp:
    def __init__(self, candidates):
        self.candidates = candidates


class _FakeModels:
    def __init__(self, captured, resp):
        self._captured = captured
        self._resp = resp

    def generate_content(self, model, contents):
        self._captured["model"] = model
        self._captured["contents"] = contents
        return self._resp


class _FakeClient:
    def __init__(self, captured, resp):
        self._captured = captured
        self.models = _FakeModels(captured, resp)


def test_transport_returns_image_bytes_from_inline_data(monkeypatch):
    captured = {}
    resp = _FakeResp(candidates=[_Candidate(parts=[_Part(inline_data=_InlineData(b"IMGBYTES"))])])
    monkeypatch.setattr(
        "app.clients.gemini_image_transport.genai.Client",
        lambda api_key: _FakeClient(captured, resp),
    )

    edit = make_gemini_image_transport(api_key="k", model="gemini-3-pro-image-preview")
    out = edit(PNG, "make it ascii", {})

    assert out == b"IMGBYTES"
    assert captured["model"] == "gemini-3-pro-image-preview"
    assert captured["contents"][0] == "make it ascii"
    assert len(captured["contents"]) == 2


def test_transport_raises_when_no_image_part_returned(monkeypatch):
    captured = {}
    resp = _FakeResp(candidates=[_Candidate(parts=[_Part(inline_data=None)])])
    monkeypatch.setattr(
        "app.clients.gemini_image_transport.genai.Client",
        lambda api_key: _FakeClient(captured, resp),
    )

    edit = make_gemini_image_transport(api_key="k", model="m")
    with pytest.raises(RuntimeError):
        edit(PNG, "make it ascii", {})


def test_transport_raises_when_no_candidates(monkeypatch):
    captured = {}
    resp = _FakeResp(candidates=[])
    monkeypatch.setattr(
        "app.clients.gemini_image_transport.genai.Client",
        lambda api_key: _FakeClient(captured, resp),
    )

    edit = make_gemini_image_transport(api_key="k", model="m")
    with pytest.raises(RuntimeError):
        edit(PNG, "prompt", {})
