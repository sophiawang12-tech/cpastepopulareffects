from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 各家模型 key 都可选：只填你实际要用的那家即可。
    anthropic_api_key: str | None = None
    fal_key: str | None = None
    gemini_api_key: str | None = None

    # 反解两段式：第一阶段看图理解，第二阶段蒸馏成结构化 recipe。
    # 均可用环境变量覆盖成你账号里能调的型号。
    vision_model: str = "gemini-3.5-flash"          # 阶段一：看图理解
    distiller_model: str = "gemini-3.5-flash"       # 阶段二：蒸馏 recipe（未来可指向 Claude）
    image_gen_model: str = "gemini-3-pro-image-preview"  # M2 复刻用

    storage_dir: Path = Path("data/storage")
    database_url: str = "sqlite:///./data/app.db"
