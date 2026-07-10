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
