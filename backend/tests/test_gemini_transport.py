from app.clients.gemini_transport import make_gemini_transport, sniff_mime

PNG = b"\x89PNG\r\n\x1a\n\x00\x00rest"
JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF"
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 "


def test_sniff_mime_recognizes_common_formats():
    assert sniff_mime(PNG) == "image/png"
    assert sniff_mime(JPEG) == "image/jpeg"
    assert sniff_mime(WEBP) == "image/webp"
    assert sniff_mime(b"GIF89a...") == "image/gif"
    assert sniff_mime(b"not an image") == "application/octet-stream"


class _FakeResp:
    def __init__(self, text):
        self.text = text


class _FakeModels:
    def __init__(self, captured):
        self._captured = captured

    def generate_content(self, model, contents):
        self._captured["model"] = model
        self._captured["contents"] = contents
        return _FakeResp('{"prompt_text": "ok"}')


class _FakeClient:
    def __init__(self, captured):
        self._captured = captured
        self.models = _FakeModels(captured)


def test_transport_builds_contents_and_returns_text(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        "app.clients.gemini_transport.genai.Client",
        lambda api_key: _FakeClient(captured),
    )

    transport = make_gemini_transport(api_key="k", model="gemini-2.5-pro")
    out = transport("reverse this style", [PNG, JPEG])

    assert out == '{"prompt_text": "ok"}'
    assert captured["model"] == "gemini-2.5-pro"
    # 第一个是提示词字符串，后面是两张图的 Part
    assert captured["contents"][0] == "reverse this style"
    assert len(captured["contents"]) == 3


def test_transport_returns_empty_string_when_text_is_none(monkeypatch):
    monkeypatch.setattr(
        "app.clients.gemini_transport.genai.Client",
        lambda api_key: type(
            "C", (), {"models": type(
                "M", (), {"generate_content": lambda self, model, contents: _FakeResp(None)},
            )()},
        )(),
    )
    transport = make_gemini_transport(api_key="k", model="m")
    assert transport("p", []) == ""
