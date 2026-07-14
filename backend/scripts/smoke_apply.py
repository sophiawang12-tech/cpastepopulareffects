"""端到端复刻：把解析出的模板套到一张输入图上，生成复刻结果并保存。

用法（在 backend/ 下，.env 里设好 GEMINI_API_KEY）：

    PYTHONPATH=. uv run python scripts/smoke_apply.py <模板.json> <输入图> <输出图> [key=value ...]

例：
    PYTHONPATH=. uv run python scripts/smoke_apply.py \\
        ../test/style_template.json ../test/input.jpg ../test/output.png \\
        stretch_path=horizontal band_density=0.6
"""

import json
import sys

from app.clients.gemini_image_transport import make_gemini_image_transport
from app.clients.imageedit_client import ImageEditClient
from app.config import Settings
from app.models import Template
from app.services.reproducer import Reproducer, fill_prompt


def main(argv: list[str]) -> None:
    if len(argv) < 3:
        print(__doc__)
        raise SystemExit(2)

    template_path, input_path, output_path, *raw_overrides = argv
    overrides: dict = {}
    for kv in raw_overrides:
        k, _, v = kv.partition("=")
        try:
            overrides[k] = float(v)
        except ValueError:
            overrides[k] = v

    settings = Settings()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY 未设置：请在 backend/.env 里填 GEMINI_API_KEY=...")
        raise SystemExit(1)

    template = Template(**json.loads(open(template_path, "rb").read()))
    image = open(input_path, "rb").read()

    editor = ImageEditClient(
        make_gemini_image_transport(settings.gemini_api_key, settings.image_gen_model)
    )
    reproducer = Reproducer(editor=editor)

    print(f"复刻中：模型={settings.image_gen_model}")
    print(f"填充后的指令：\n{fill_prompt(template, overrides)}\n")
    print("（图像生成通常需要 ~40s）...")

    result = reproducer.reproduce(template, image, overrides)
    with open(output_path, "wb") as f:
        f.write(result)
    print(f"完成 → {output_path}（{len(result)} bytes）")


if __name__ == "__main__":
    main(sys.argv[1:])
