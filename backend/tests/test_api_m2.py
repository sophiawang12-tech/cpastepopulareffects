import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_reproducer, get_storage, get_template_parser
from app.clients.imageedit_client import ImageEditClient
from app.clients.vlm_client import VLMClient
from app.db import create_db_and_tables, init_engine
from app.main import app
from app.services.reproducer import Reproducer
from app.services.template_parser import TemplateParser
from app.storage import LocalStorage

FAKE_PAYLOAD = {
    "name": "像素拉伸",
    "type": "slit-scan",
    "description": "把主体拖尾拉成水平色带",
    "key_attributes": ["水平拉伸", "保主体"],
    "prompt_text": "stretch {dir}",
    "params": [{"name": "dir", "type": "enum", "default": "h",
                "options": ["h", "v"], "description": "方向"}],
    "preserve": ["主体结构"],
}


@pytest.fixture
def m2_client(tmp_path):
    init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()

    understander = VLMClient(complete_fn=lambda prompt, images: "analysis")
    distiller = VLMClient(complete_fn=lambda prompt, images: json.dumps(FAKE_PAYLOAD))
    parser = TemplateParser(understander=understander, distiller=distiller)

    editor = ImageEditClient(edit_fn=lambda image, prompt, params: b"IMG")
    reproducer = Reproducer(editor=editor)

    storage = LocalStorage(tmp_path / "storage")

    app.dependency_overrides[get_template_parser] = lambda: parser
    app.dependency_overrides[get_reproducer] = lambda: reproducer
    app.dependency_overrides[get_storage] = lambda: storage
    yield TestClient(app)
    app.dependency_overrides.clear()


def _parse_one_effect(client) -> str:
    files = [("references", ("a.png", b"\x89PNG-a", "image/png"))]
    resp = client.post("/effects/parse", files=files)
    assert resp.status_code == 200
    return resp.json()["id"]


def test_parse_endpoint_saves_and_returns_effect(m2_client):
    files = [
        ("references", ("a.png", b"\x89PNG-a", "image/png")),
        ("references", ("b.png", b"\x89PNG-b", "image/png")),
    ]
    resp = m2_client.post("/effects/parse", files=files)

    assert resp.status_code == 200
    body = resp.json()
    assert body["id"]
    assert body["name"] == "像素拉伸"
    assert body["type"] == "slit-scan"
    assert body["params"][0]["name"] == "dir"

    got = m2_client.get(f"/effects/{body['id']}")
    assert got.status_code == 200
    got_body = got.json()
    assert got_body["id"] == body["id"]
    assert got_body["params"][0]["name"] == "dir"


def test_parse_endpoint_rejects_no_files(m2_client):
    resp = m2_client.post("/effects/parse", files=[])
    assert resp.status_code == 422


def test_get_effect_missing_returns_404(m2_client):
    resp = m2_client.get("/effects/does-not-exist")
    assert resp.status_code == 404


def test_patch_effect_updates_param_default(m2_client):
    effect_id = _parse_one_effect(m2_client)

    patch_body = {
        "params": [{"name": "dir", "type": "enum", "default": "v",
                    "options": ["h", "v"], "description": "方向"}],
    }
    resp = m2_client.patch(f"/effects/{effect_id}", json=patch_body)
    assert resp.status_code == 200
    assert resp.json()["params"][0]["default"] == "v"

    got = m2_client.get(f"/effects/{effect_id}")
    assert got.json()["params"][0]["default"] == "v"


def test_apply_runs_job_synchronously_and_result_asset_available(m2_client):
    effect_id = _parse_one_effect(m2_client)

    apply_resp = m2_client.post(
        f"/effects/{effect_id}/apply",
        files={"input": ("in.png", b"\x89PNG-in", "image/png")},
        data={"overrides": json.dumps({"dir": "v"})},
    )
    assert apply_resp.status_code == 202
    job_id = apply_resp.json()["job_id"]
    assert job_id

    job_resp = m2_client.get(f"/jobs/{job_id}")
    assert job_resp.status_code == 200
    job_body = job_resp.json()
    assert job_body["status"] == "done"
    assert job_body["progress"] == 100
    assert job_body["stage"] == "done"
    assert job_body["error"] is None
    result_asset_id = job_body["result_asset_id"]
    assert result_asset_id

    asset_resp = m2_client.get(f"/assets/{result_asset_id}")
    assert asset_resp.status_code == 200
    assert asset_resp.content == b"IMG"
    assert asset_resp.headers["content-type"] == "image/png"


def test_apply_missing_effect_returns_404(m2_client):
    resp = m2_client.post(
        "/effects/does-not-exist/apply",
        files={"input": ("in.png", b"\x89PNG-in", "image/png")},
        data={"overrides": "{}"},
    )
    assert resp.status_code == 404


def test_get_job_missing_returns_404(m2_client):
    resp = m2_client.get("/jobs/does-not-exist")
    assert resp.status_code == 404


def test_get_asset_missing_returns_404(m2_client):
    resp = m2_client.get("/assets/does-not-exist")
    assert resp.status_code == 404
