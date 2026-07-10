import pytest

from app.storage import LocalStorage


def test_put_then_get_roundtrip(tmp_path):
    store = LocalStorage(base_dir=tmp_path)
    path = store.put("refs/a.png", b"\x89PNG-data")
    assert path.exists()
    assert store.get("refs/a.png") == b"\x89PNG-data"


def test_exists(tmp_path):
    store = LocalStorage(base_dir=tmp_path)
    assert store.exists("missing.png") is False
    store.put("here.png", b"x")
    assert store.exists("here.png") is True


def test_get_missing_raises(tmp_path):
    store = LocalStorage(base_dir=tmp_path)
    with pytest.raises(FileNotFoundError):
        store.get("nope.png")


def test_put_creates_nested_dirs(tmp_path):
    store = LocalStorage(base_dir=tmp_path)
    store.put("a/b/c/d.png", b"x")
    assert (tmp_path / "a" / "b" / "c" / "d.png").exists()
