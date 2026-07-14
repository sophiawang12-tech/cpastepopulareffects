from functools import lru_cache

from fastapi import Depends, FastAPI, File, UploadFile

from app.clients.gemini_transport import make_gemini_transport
from app.clients.vlm_client import VLMClient
from app.config import Settings
from app.models import Template
from app.services.template_parser import TemplateParser

app = FastAPI(title="LoRA Platform")


@lru_cache
def get_vlm_client() -> VLMClient:
    """构造由真实 Gemini transport 驱动的 VLMClient。

    缓存以复用底层 genai client。测试通过 app.dependency_overrides 注入 fake，
    不会走到这里，因此单测无需 API key、不触网。
    """
    settings = Settings()
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY 未设置——在 backend/.env 里填 GEMINI_API_KEY=... "
            "(可选 GEMINI_MODEL 覆盖模型名)。"
        )
    transport = make_gemini_transport(
        api_key=settings.gemini_api_key, model=settings.gemini_model
    )
    return VLMClient(complete_fn=transport)


@app.post("/styles/{style_id}/parse", response_model=Template)
def parse_style(
    style_id: str,
    references: list[UploadFile] = File(...),
    vlm: VLMClient = Depends(get_vlm_client),
) -> Template:
    images = [f.file.read() for f in references]
    parser = TemplateParser(vlm=vlm)
    return parser.parse(style_id=style_id, reference_images=images)
