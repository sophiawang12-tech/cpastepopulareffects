"""共享依赖装配：parser / reproducer / storage / DB 仓储。

真实实现（走 Gemini、写真实磁盘/DB）；测试通过 app.dependency_overrides 注入 fake，
不会走到构造真实 transport 的代码，因此单测无需 API key、不触网、不写真实数据目录。
"""

from functools import lru_cache

from fastapi import Depends
from sqlmodel import Session

from app.clients.gemini_image_transport import make_gemini_image_transport
from app.clients.gemini_transport import make_gemini_transport
from app.clients.imageedit_client import ImageEditClient
from app.clients.vlm_client import VLMClient
from app.config import Settings
from app.db import get_session
from app.services.assets import AssetService
from app.services.effects import EffectRepository
from app.services.optimizer import Optimizer
from app.services.reproducer import Reproducer
from app.services.scorer import Scorer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_template_parser() -> TemplateParser:
    """构造两段式反解器：understander(看图) + distiller(蒸馏)，均走真实 Gemini。

    缓存以复用底层 genai client。测试通过 app.dependency_overrides 注入 fake，
    不会走到这里，因此单测无需 API key、不触网。
    """
    settings = get_settings()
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


@lru_cache
def get_reproducer() -> Reproducer:
    """构造复刻器：走真实 Gemini 图像编辑模型。测试同样通过 dependency_overrides 注入 fake。"""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError(
            "GEMINI_API_KEY 未设置——在 backend/.env 里填 GEMINI_API_KEY=... "
            "(可选 IMAGE_GEN_MODEL 覆盖模型名)。"
        )
    editor = ImageEditClient(
        make_gemini_image_transport(settings.gemini_api_key, settings.image_gen_model)
    )
    return Reproducer(editor=editor)


@lru_cache
def get_scorer() -> Scorer:
    """VLM 视觉评分器（走 vision_model）。测试通过 dependency_overrides 注入 fake。"""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY 未设置——在 backend/.env 里填 GEMINI_API_KEY=...")
    vlm = VLMClient(make_gemini_transport(settings.gemini_api_key, settings.vision_model))
    return Scorer(vlm)


@lru_cache
def get_optimizer() -> Optimizer:
    """效果预设优化器（文本 LLM，走 distiller_model）。测试通过 override 注入 fake。"""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY 未设置——在 backend/.env 里填 GEMINI_API_KEY=...")
    vlm = VLMClient(make_gemini_transport(settings.gemini_api_key, settings.distiller_model))
    return Optimizer(vlm)


@lru_cache
def get_storage() -> LocalStorage:
    return LocalStorage(get_settings().storage_dir)


def get_asset_service(
    storage: LocalStorage = Depends(get_storage),
    session: Session = Depends(get_session),
) -> AssetService:
    return AssetService(storage, session)


def get_effect_repository(session: Session = Depends(get_session)) -> EffectRepository:
    return EffectRepository(session)
