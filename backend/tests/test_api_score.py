import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import (
    get_reproducer,
    get_scorer,
    get_storage,
    get_template_parser,
)
from app.clients.imageedit_client import ImageEditClient
from app.clients.vlm_client import VLMClient
from app.db import create_db_and_tables, init_engine
from app.main import app
from app.models import Recipe
from app.services.reproducer import Reproducer
from app.services.scorer import Scorer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage

RECIPE = {
    "name": "像素拉伸", "type": "slit-scan", "description": "拖尾色带",
    "key_attributes": [], "prompt_text": "stretch {dir}",
    "params": [{"name": "dir", "type": "enum", "default": "h",
                "options": ["h", "v"], "description": "方向"}],
    "preserve": [],
}

SCORE = {
    "total": 82,
    "dimensions": [{"name": "风格相似度", "score": 85, "comment": "接近"}],
    "comment": "整体不错",
}


class _FakeScorer(Scorer):
    def __init__(self):
        pass

    def score(self, recipe, input_image, output_image):
        return dict(SCORE)


@pytest.fixture
def client(tmp_path):
    init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()

    parser = TemplateParser(
        understander=VLMClient(lambda p, i: "analysis"),
        distiller=VLMClient(lambda p, i: json.dumps(RECIPE)),
    )
    reproducer = Reproducer(editor=ImageEditClient(edit_fn=lambda i, p, pa: b"OUT"))
    storage = LocalStorage(tmp_path / "storage")

    app.dependency_overrides[get_template_parser] = lambda: parser
    app.dependency_overrides[get_reproducer] = lambda: reproducer
    app.dependency_overrides[get_storage] = lambda: storage
    app.dependency_overrides[get_scorer] = lambda: _FakeScorer()
    yield TestClient(app)
    app.dependency_overrides.clear()


def _make_result(client) -> str:
    eid = client.post(
        "/effects/parse",
        files=[("references", ("a.png", b"\x89PNG", "image/png"))],
    ).json()["id"]
    job_id = client.post(
        f"/effects/{eid}/apply",
        files=[("input", ("in.jpg", b"INPUT", "image/jpeg"))],
        data={"overrides": "{}"},
    ).json()["job_id"]
    return job_id


def test_score_endpoint_returns_score(client):
    job_id = _make_result(client)
    resp = client.post(f"/jobs/{job_id}/score")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 82
    assert body["dimensions"][0]["name"] == "风格相似度"
    assert body["comment"] == "整体不错"


def test_score_missing_job_returns_404(client):
    resp = client.post("/jobs/nope/score")
    assert resp.status_code == 404
