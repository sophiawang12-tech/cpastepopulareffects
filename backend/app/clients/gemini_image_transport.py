"""真实 Gemini 图像编辑 transport：接 ImageEditClient 的 edit_fn 插口。

用 gemini-3-pro-image-preview 之类的图像生成/编辑模型：输入图 + 指令 → 输出图。
返回值是输出图的字节。
"""

from google import genai
from google.genai import types

from app.clients.gemini_transport import sniff_mime
from app.clients.imageedit_client import EditFn


def make_gemini_image_transport(api_key: str, model: str) -> EditFn:
    client = genai.Client(api_key=api_key)

    def edit(image: bytes, prompt: str, params: dict) -> bytes:
        contents = [
            prompt,
            types.Part.from_bytes(data=image, mime_type=sniff_mime(image)),
        ]
        resp = client.models.generate_content(model=model, contents=contents)
        for candidate in resp.candidates or []:
            for part in candidate.content.parts or []:
                inline = getattr(part, "inline_data", None)
                if inline is not None and inline.data:
                    return inline.data
        raise RuntimeError("Gemini image model 未返回图像部分（检查模型名/额度）")

    return edit
