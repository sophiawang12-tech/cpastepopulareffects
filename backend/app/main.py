from functools import lru_cache

from fastapi import Depends, FastAPI, File, UploadFile

from app.clients.gemini_transport import make_gemini_transport
from app.clients.vlm_client import VLMClient
from app.config import Settings
from app.models import Template
from app.services.template_parser import TemplateParser

app = FastAPI(title="LoRA Platform")


@lru_cache
def get_template_parser() -> TemplateParser:
    """构造两段式反解器：understander(看图) + distiller(蒸馏)，均走真实 Gemini。

    缓存以复用底层 genai client。测试通过 app.dependency_overrides 注入 fake，
    不会走到这里，因此单测无需 API key、不触网。
    """
    settings = Settings()
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY 未设置——在 backend/.env 里填 GEMINI_API_KEY=... "
            "(可选 VISION_MODEL / DISTILLER_MODEL 覆盖模型名)。"
        )
    understander = VLMClient(
        make_gemini_transport(settings.gemini_api_key, settings.vision_model)
    )
    distiller = VLMClient(
        make_gemini_transport(settings.gemini_api_key, settings.distiller_model)
    )
    return TemplateParser(understander=understander, distiller=distiller)


@app.post("/styles/{style_id}/parse", response_model=Template)
def parse_style(
    style_id: str,
    references: list[UploadFile] = File(...),
    parser: TemplateParser = Depends(get_template_parser),
) -> Template:
    images = [f.file.read() for f in references]
    return parser.parse(style_id=style_id, reference_images=images)
