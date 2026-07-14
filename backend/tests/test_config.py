from app.config import Settings


def test_settings_reads_from_env(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("FAL_KEY", "fal-test")
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    s = Settings()
    assert s.anthropic_api_key == "sk-test"
    assert s.fal_key == "fal-test"
    assert s.storage_dir == tmp_path


def test_settings_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setenv("FAL_KEY", "y")
    monkeypatch.setenv("STORAGE_DIR", str(tmp_path))
    s = Settings()
    assert s.database_url == "sqlite:///./data/app.db"


def test_settings_model_defaults(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("VISION_MODEL", raising=False)
    monkeypatch.delenv("DISTILLER_MODEL", raising=False)
    monkeypatch.delenv("IMAGE_GEN_MODEL", raising=False)
    s = Settings(_env_file=None)
    assert s.gemini_api_key is None
    assert s.anthropic_api_key is None  # keys are now optional
    assert s.vision_model == "gemini-3.5-flash"
    assert s.distiller_model == "gemini-3.5-flash"
    assert s.image_gen_model == "gemini-3-pro-image-preview"

