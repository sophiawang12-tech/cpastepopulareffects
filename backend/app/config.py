from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # 各家模型 key 都可选：只填你实际要用的那家即可。
    anthropic_api_key: str | None = None
    fal_key: str | None = None
    gemini_api_key: str | None = None

    # VLM 模型名，可用 GEMINI_MODEL 环境变量覆盖成你账号里能调的 Pro 型号。
    gemini_model: str = "gemini-2.5-pro"

    storage_dir: Path = Path("data/storage")
    database_url: str = "sqlite:///./data/app.db"
