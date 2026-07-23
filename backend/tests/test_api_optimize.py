import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_optimizer, get_storage, get_template_parser
from app.clients.vlm_client import VLMClient
from app.db import create_db_and_tables, init_engine
from app.main import app
from app.services.optimizer import Optimizer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage

RECIPE = {
    "name": "像素拉伸", "type": "slit-scan", "description": "拖尾色带",
    "key_attributes": [], "prompt_text": "stretch {dir}",
    "params": [{"name": "dir", "type": "enum", "default": "h",
                "options": ["h", "v"], "description": "方向"}],
    "preserve": [],
}

PROPOSED = {
    "name": "像素拉伸·改", "type": "slit-scan", "description": "更夸张的拖尾",
    "key_attributes": ["更强拉伸"], "prompt_text": "stretch {dir} harder",
    "params": [{"name": "dir", "type": "enum", "default": "v",
                "options": ["h", "v"], "description": "方向"}],
    "preserve": ["主体"],
}


class _FakeOptimizer(Optimizer):
    def __init__(self):
        pass

    def propose(self, current, goal, score_summary):
        return dict(PROPOSED)


@pytest.fixture
def client(tmp_path):
    init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    parser = TemplateParser(
        understander=VLMClient(lambda p, i: "analysis"),
        distiller=VLMClient(lambda p, i: json.dumps(RECIPE)),
    )
    app.dependency_overrides[get_template_parser] = lambda: parser
    app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path / "s")
    app.dependency_overrides[get_optimizer] = lambda: _FakeOptimizer()
    yield TestClient(app)
    app.dependency_overrides.clear()


def _effect(client) -> str:
    return client.post(
        "/effects/parse", files=[("references", ("a.png", b"\x89PNG", "image/png"))]
    ).json()["id"]


def test_optimize_returns_proposed_recipe(client):
    eid = _effect(client)
    resp = client.post(f"/effects/{eid}/optimize", json={"goal": "再夸张些"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "像素拉伸·改"


def test_adopt_then_versions_then_rollback(client):
    eid = _effect(client)
    proposed = client.post(f"/effects/{eid}/optimize", json={"goal": "x"}).json()

    adopted = client.post(f"/effects/{eid}/adopt", json=proposed)
    assert adopted.status_code == 200
    assert adopted.json()["name"] == "像素拉伸·改"
    assert adopted.json()["version"] == 2

    versions = client.get(f"/effects/{eid}/versions").json()["versions"]
    assert [v["version"] for v in versions] == [1, 2]

    rolled = client.post(f"/effects/{eid}/rollback", json={"version": 1})
    assert rolled.status_code == 200
    assert rolled.json()["name"] == "像素拉伸"  # 回到原始
    # 当前配方确实回退
    assert client.get(f"/effects/{eid}").json()["name"] == "像素拉伸"


def test_optimize_missing_effect_404(client):
    resp = client.post("/effects/nope/optimize", json={"goal": "x"})
    assert resp.status_code == 404


def test_rollback_unknown_version_404(client):
    eid = _effect(client)
    resp = client.post(f"/effects/{eid}/rollback", json={"version": 99})
    assert resp.status_code == 404
