"""真实 Gemini transport：把 VLMClient 的 complete_fn 插口接到 Google GenAI SDK。

VLMClient 本身不变；这里只提供一个 `make_gemini_transport(...)` 工厂，
返回符合 `CompleteFn` 签名的函数，内部调用真实的 Gemini API。
"""

from google import genai
from google.genai import types

from app.clients.vlm_client import CompleteFn


def sniff_mime(data: bytes) -> str:
    """从图片首字节推断 mime type，尽量别把 jpeg 当 png 传。"""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"GIF87a") or data.startswith(b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "application/octet-stream"


def make_gemini_transport(api_key: str, model: str) -> CompleteFn:
    client = genai.Client(api_key=api_key)

    def complete(prompt: str, images: list[bytes]) -> str:
        contents: list = [prompt]
        for img in images:
            contents.append(
                types.Part.from_bytes(data=img, mime_type=sniff_mime(img))
            )
        resp = client.models.generate_content(model=model, contents=contents)
        return resp.text or ""

    return complete
