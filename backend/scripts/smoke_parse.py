"""端到端冒烟测试：用真实 Gemini 反解一组参考图为模板。

用法（在 backend/ 下，先在 backend/.env 里设好 GEMINI_API_KEY）：

    uv run python scripts/smoke_parse.py 参考图1.png 参考图2.jpg

会打印 Gemini 反解出的结构化 Template（JSON）。这是验证 M1 真通了的方式。
"""

import sys

from app.clients.gemini_transport import make_gemini_transport
from app.clients.vlm_client import VLMClient
from app.config import Settings
from app.services.template_parser import TemplateParser


def main(paths: list[str]) -> None:
    if not paths:
        print("请传入至少一张参考图路径，例如：uv run python scripts/smoke_parse.py a.png b.jpg")
        raise SystemExit(2)

    settings = Settings()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY 未设置：请在 backend/.env 里填 GEMINI_API_KEY=...")
        raise SystemExit(1)

    images = [open(p, "rb").read() for p in paths]
    understander = VLMClient(
        make_gemini_transport(settings.gemini_api_key, settings.vision_model)
    )
    distiller = VLMClient(
        make_gemini_transport(settings.gemini_api_key, settings.distiller_model)
    )
    parser = TemplateParser(understander=understander, distiller=distiller)

    print(
        f"两段式反解 {len(images)} 张参考图："
        f"看图={settings.vision_model} → 蒸馏={settings.distiller_model} ...\n"
    )
    template = parser.parse(style_id="smoke", reference_images=images)
    print(template.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main(sys.argv[1:])
