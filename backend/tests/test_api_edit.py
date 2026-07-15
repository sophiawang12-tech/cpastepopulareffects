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

RECIPE = {
    "name": "像素拉伸", "type": "slit-scan", "description": "拖尾色带",
    "key_attributes": [], "prompt_text": "stretch {dir}",
    "params": [{"name": "dir", "type": "enum", "default": "h",
                "options": ["h", "v"], "description": "方向"}],
    "preserve": [],
}


@pytest.fixture
def client(tmp_path):
    init_engine(f"sqlite:///{tmp_path}/t.db")
    create_db_and_tables()
    parser = TemplateParser(
        understander=VLMClient(lambda p, i: "analysis"),
        distiller=VLMClient(lambda p, i: json.dumps(RECIPE)),
    )
    # editor 回显 prompt，便于断言二次编辑用了 instruction
    editor = ImageEditClient(edit_fn=lambda i, p, pa: ("PROMPT:" + p).encode())
    app.dependency_overrides[get_template_parser] = lambda: parser
    app.dependency_overrides[get_reproducer] = lambda: Reproducer(editor=editor)
    app.dependency_overrides[get_storage] = lambda: LocalStorage(tmp_path / "s")
    yield TestClient(app)
    app.dependency_overrides.clear()


def _first_result(client) -> str:
    eid = client.post(
        "/effects/parse", files=[("references", ("a.png", b"\x89PNG", "image/png"))]
    ).json()["id"]
    return client.post(
        f"/effects/{eid}/apply",
        files=[("input", ("in.jpg", b"INPUT", "image/jpeg"))],
        data={"overrides": "{}"},
    ).json()["job_id"]


def test_edit_creates_child_version_using_instruction(client):
    parent = _first_result(client)
    resp = client.post(f"/jobs/{parent}/edit", data={"instruction": "再强调字符盖住褶皱"})
    assert resp.status_code == 202
    child = resp.json()["job_id"]

    child_job = client.get(f"/jobs/{child}").json()
    assert child_job["status"] == "done"
    # 二次编辑用 instruction 当 prompt（editor 回显）
    result = client.get(f"/assets/{child_job['result_asset_id']}").content
    assert "再强调字符盖住褶皱".encode() in result


def test_lineage_returns_chain_root_first(client):
    parent = _first_result(client)
    child = client.post(
        f"/jobs/{parent}/edit", data={"instruction": "第一次微调"}
    ).json()["job_id"]

    lineage = client.get(f"/jobs/{child}/lineage").json()["versions"]
    assert [v["job_id"] for v in lineage] == [parent, child]
    assert lineage[0]["instruction"] is None
    assert lineage[1]["instruction"] == "第一次微调"


def test_edit_rejects_empty_instruction(client):
    parent = _first_result(client)
    resp = client.post(f"/jobs/{parent}/edit", data={"instruction": "   "})
    assert resp.status_code == 422


def test_edit_missing_parent_404(client):
    resp = client.post("/jobs/nope/edit", data={"instruction": "x"})
    assert resp.status_code == 404
