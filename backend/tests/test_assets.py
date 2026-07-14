import pytest
from sqlmodel import Session

from app.db import init_engine, create_db_and_tables
from app.services.assets import AssetService
from app.storage import LocalStorage


@pytest.fixture
def service(tmp_path):
    eng = init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    storage = LocalStorage(tmp_path / "storage")
    session = Session(eng)
    yield AssetService(storage, session)
    session.close()


def test_put_writes_bytes_and_registers_asset(service):
    asset = service.put(b"hello", kind="input", content_type="image/png", asset_id="a1")
    assert asset.id == "a1"
    assert asset.kind == "input"
    assert asset.content_type == "image/png"


def test_get_bytes_reads_back_written_data(service):
    service.put(b"hello", kind="input", content_type="image/png", asset_id="a1")
    assert service.get_bytes("a1") == b"hello"


def test_get_returns_asset_row(service):
    service.put(b"hello", kind="result", content_type="image/jpeg", asset_id="a2")
    asset = service.get("a2")
    assert asset.kind == "result"
    assert asset.content_type == "image/jpeg"


def test_get_bytes_missing_id_raises_key_error(service):
    with pytest.raises(KeyError):
        service.get_bytes("missing")


def test_get_missing_id_raises_key_error(service):
    with pytest.raises(KeyError):
        service.get("missing")
