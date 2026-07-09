# LoRA 平台 M0+M1（骨架 + 模板反解）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 交付第一个可运行、可演示的纵切片——用户上传一组参考图，平台经 VLM 反解出「风格描述 + 可调参数」结构化模板并通过 HTTP 返回。

**Architecture:** FastAPI 单体后端。所有外部模型调用封装在 `clients/` 里，且都以**可注入的 transport 函数**为依赖——因此全部业务逻辑可在不触网、不需要 API key 的情况下用 fake transport 做单元测试。存储用本地文件系统抽象。M0 建基础设施（config / storage / VLM client / 图像编辑 client），M1 在其上实现 `template_parser` 服务与 `/styles/{id}/parse` 接口。

**Tech Stack:** Python 3.12、FastAPI、pydantic v2 + pydantic-settings、pytest、uv（依赖管理）。图像编辑 transport 目标是 fal.ai，VLM transport 目标是 Anthropic Claude —— 但真实 SDK 接线放在 M2/M3 首次实跑时做，本计划只建可注入接口 + fake 测试。

---

## File Structure

```
backend/
  pyproject.toml              # 依赖与 pytest 配置
  app/
    __init__.py
    config.py                 # Settings（env → 配置）
    storage.py                # LocalStorage：图片读写抽象
    models.py                 # pydantic：TemplateParam / Template
    clients/
      __init__.py
      vlm_client.py           # VLMClient：包一个 complete_fn，提供 parse_template
      imageedit_client.py     # ImageEditClient：包一个 edit_fn，提供 edit
    services/
      __init__.py
      template_parser.py      # TemplateParser：参考图 → Template
    main.py                   # FastAPI app + /styles/{id}/parse
  tests/
    __init__.py
    conftest.py               # 共享 fixtures（fake transports、tmp storage）
    test_config.py
    test_storage.py
    test_vlm_client.py
    test_models.py
    test_template_parser.py
    test_imageedit_client.py
    test_api_parse.py
```

每个文件单一职责：`config` 只管配置；`storage` 只管字节读写；每个 client 只包一个外部能力且 transport 可注入；`template_parser` 只做「图→模板」编排；`main` 只做 HTTP 接线。

---

## Task 1: 项目脚手架 + 配置

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py` (空文件)
- Create: `backend/app/config.py`
- Create: `backend/tests/__init__.py` (空文件)
- Test: `backend/tests/test_config.py`

- [ ] **Step 1: 写 pyproject.toml**

Create `backend/pyproject.toml`:

```toml
[project]
name = "lora-platform"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn>=0.30",
    "pydantic>=2.7",
    "pydantic-settings>=2.3",
    "python-multipart>=0.0.9",
]

[dependency-groups]
dev = ["pytest>=8.2", "httpx>=0.27"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

- [ ] **Step 2: 创建环境并安装**

Run:
```bash
cd backend && uv venv && uv sync --dev
```
Expected: 虚拟环境创建成功，依赖安装完成（若无 `uv`，用 `python3.12 -m venv .venv && .venv/bin/pip install -e . pytest httpx`）。

- [ ] **Step 3: 写失败测试**

Create `backend/tests/test_config.py`:

```python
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
```

- [ ] **Step 4: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_config.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.config'`

- [ ] **Step 5: 写实现**

Create `backend/app/__init__.py` (empty) and `backend/tests/__init__.py` (empty).

Create `backend/app/config.py`:

```python
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str
    fal_key: str
    storage_dir: Path
    database_url: str = "sqlite:///./data/app.db"
```

- [ ] **Step 6: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_config.py -v`
Expected: PASS（2 passed）

- [ ] **Step 7: 提交**

```bash
cd backend && git add pyproject.toml app/__init__.py app/config.py tests/__init__.py tests/test_config.py
git commit -m "feat: 项目脚手架与配置"
```

---

## Task 2: 本地存储抽象

**Files:**
- Create: `backend/app/storage.py`
- Test: `backend/tests/test_storage.py`

- [ ] **Step 1: 写失败测试**

Create `backend/tests/test_storage.py`:

```python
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_storage.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.storage'`

- [ ] **Step 3: 写实现**

Create `backend/app/storage.py`:

```python
from pathlib import Path


class LocalStorage:
    """按 key 读写字节，key 是相对 base_dir 的路径。"""

    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def path(self, key: str) -> Path:
        return self.base_dir / key

    def put(self, key: str, data: bytes) -> Path:
        p = self.path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return p

    def get(self, key: str) -> bytes:
        return self.path(key).read_bytes()

    def exists(self, key: str) -> bool:
        return self.path(key).exists()
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_storage.py -v`
Expected: PASS（4 passed）

- [ ] **Step 5: 提交**

```bash
cd backend && git add app/storage.py tests/test_storage.py
git commit -m "feat: 本地存储抽象"
```

---

## Task 3: Template 数据模型

**Files:**
- Create: `backend/app/models.py`
- Test: `backend/tests/test_models.py`

- [ ] **Step 1: 写失败测试**

Create `backend/tests/test_models.py`:

```python
import pytest
from pydantic import ValidationError

from app.models import Template, TemplateParam


def test_param_float_with_range():
    p = TemplateParam(
        name="char_density", type="float", default=0.7, min=0.0, max=1.0,
        description="ASCII 字符密度",
    )
    assert p.default == 0.7
    assert p.min == 0.0


def test_param_enum_requires_options():
    p = TemplateParam(
        name="palette", type="enum", default="green-on-black",
        options=["green-on-black", "amber"], description="配色",
    )
    assert "amber" in p.options


def test_template_holds_params_and_preserve():
    t = Template(
        style_id="ascii",
        version=1,
        prompt_text="Render subject as green ASCII art on black.",
        params=[TemplateParam(name="char_density", type="float", default=0.7,
                              min=0.0, max=1.0, description="密度")],
        preserve=["face structure", "pose"],
    )
    assert t.version == 1
    assert t.params[0].name == "char_density"
    assert "pose" in t.preserve


def test_template_rejects_unknown_param_type():
    with pytest.raises(ValidationError):
        TemplateParam(name="x", type="matrix", default=1, description="bad")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_models.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.models'`

- [ ] **Step 3: 写实现**

Create `backend/app/models.py`:

```python
from typing import Any, Literal

from pydantic import BaseModel

ParamType = Literal["float", "int", "enum", "bool"]


class TemplateParam(BaseModel):
    name: str
    type: ParamType
    default: Any
    description: str
    min: float | None = None
    max: float | None = None
    options: list[str] | None = None


class Template(BaseModel):
    style_id: str
    version: int
    prompt_text: str
    params: list[TemplateParam] = []
    preserve: list[str] = []
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_models.py -v`
Expected: PASS（4 passed）

- [ ] **Step 5: 提交**

```bash
cd backend && git add app/models.py tests/test_models.py
git commit -m "feat: Template 与 TemplateParam 数据模型"
```

---

## Task 4: VLM Client（可注入 transport）

**Files:**
- Create: `backend/app/clients/__init__.py` (空文件)
- Create: `backend/app/clients/vlm_client.py`
- Test: `backend/tests/test_vlm_client.py`

**说明:** `VLMClient` 不直接调 Anthropic SDK，而是包一个 `complete_fn(prompt, images) -> str`。真实实现（连 Claude）在 M2/M3 首次实跑时提供；现在用 fake 完全离线测试。`parse_template` 负责拼提示词、调用 transport、从返回文本中抽出 JSON。

- [ ] **Step 1: 写失败测试**

Create `backend/tests/test_vlm_client.py`:

```python
import json

import pytest

from app.clients.vlm_client import VLMClient, extract_json


def test_extract_json_from_fenced_block():
    raw = 'Here you go:\n```json\n{"a": 1}\n```\ndone'
    assert extract_json(raw) == {"a": 1}


def test_extract_json_from_bare_object():
    assert extract_json('{"b": 2}') == {"b": 2}


def test_extract_json_raises_on_none():
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_parse_template_calls_transport_with_images():
    captured = {}

    def fake_complete(prompt, images):
        captured["prompt"] = prompt
        captured["n_images"] = len(images)
        return json.dumps({
            "prompt_text": "green ascii on black",
            "params": [], "preserve": ["pose"],
        })

    client = VLMClient(complete_fn=fake_complete)
    result = client.parse_template([b"img1", b"img2"])

    assert captured["n_images"] == 2
    assert result["preserve"] == ["pose"]
    assert "prompt_text" in result
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_vlm_client.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.clients'`

- [ ] **Step 3: 写实现**

Create `backend/app/clients/__init__.py` (empty).

Create `backend/app/clients/vlm_client.py`:

```python
import json
import re
from typing import Callable

CompleteFn = Callable[[str, list[bytes]], str]

_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)
_BARE = re.compile(r"\{.*\}", re.DOTALL)

PARSE_INSTRUCTION = (
    "You are given reference images of a single visual style. "
    "Reverse-engineer a reusable template. Respond with ONLY a JSON object: "
    '{"prompt_text": str, "params": [{"name","type","default","description",'
    '"min?","max?","options?"}], "preserve": [str]}. '
    "params are user-adjustable knobs of the style; preserve lists subject "
    "semantics that must survive the edit (e.g. face structure, pose)."
)


def extract_json(raw: str) -> dict:
    m = _FENCE.search(raw) or _BARE.search(raw)
    if not m:
        raise ValueError(f"no JSON object found in VLM output: {raw!r}")
    return json.loads(m.group(1) if m.re is _FENCE else m.group(0))


class VLMClient:
    def __init__(self, complete_fn: CompleteFn):
        self._complete = complete_fn

    def parse_template(self, reference_images: list[bytes]) -> dict:
        raw = self._complete(PARSE_INSTRUCTION, reference_images)
        return extract_json(raw)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_vlm_client.py -v`
Expected: PASS（4 passed）

- [ ] **Step 5: 提交**

```bash
cd backend && git add app/clients/__init__.py app/clients/vlm_client.py tests/test_vlm_client.py
git commit -m "feat: VLMClient 与 parse_template（可注入 transport）"
```

---

## Task 5: ImageEdit Client（可注入 transport）

**Files:**
- Create: `backend/app/clients/imageedit_client.py`
- Test: `backend/tests/test_imageedit_client.py`

**说明:** 与 VLMClient 对称：包一个 `edit_fn(image, prompt, params) -> bytes`。M0 就建好接口，M2 复刻时接真实 fal transport。

- [ ] **Step 1: 写失败测试**

Create `backend/tests/test_imageedit_client.py`:

```python
from app.clients.imageedit_client import ImageEditClient


def test_edit_passes_through_to_transport():
    captured = {}

    def fake_edit(image, prompt, params):
        captured["image"] = image
        captured["prompt"] = prompt
        captured["params"] = params
        return b"edited-bytes"

    client = ImageEditClient(edit_fn=fake_edit)
    out = client.edit(b"input", "make it ascii", {"char_density": 0.7})

    assert out == b"edited-bytes"
    assert captured["prompt"] == "make it ascii"
    assert captured["params"]["char_density"] == 0.7


def test_edit_defaults_params_to_empty_dict():
    seen = {}

    def fake_edit(image, prompt, params):
        seen["params"] = params
        return b"x"

    ImageEditClient(edit_fn=fake_edit).edit(b"i", "p")
    assert seen["params"] == {}
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_imageedit_client.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.clients.imageedit_client'`

- [ ] **Step 3: 写实现**

Create `backend/app/clients/imageedit_client.py`:

```python
from typing import Callable

EditFn = Callable[[bytes, str, dict], bytes]


class ImageEditClient:
    def __init__(self, edit_fn: EditFn):
        self._edit = edit_fn

    def edit(self, image: bytes, prompt: str, params: dict | None = None) -> bytes:
        return self._edit(image, prompt, params or {})
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_imageedit_client.py -v`
Expected: PASS（2 passed）

- [ ] **Step 5: 提交**

```bash
cd backend && git add app/clients/imageedit_client.py tests/test_imageedit_client.py
git commit -m "feat: ImageEditClient（可注入 transport）"
```

---

## Task 6: TemplateParser 服务

**Files:**
- Create: `backend/app/services/__init__.py` (空文件)
- Create: `backend/app/services/template_parser.py`
- Test: `backend/tests/test_template_parser.py`

**说明:** 编排层：调用 `VLMClient.parse_template`，把返回 dict 校验/构造成 `Template`（补上 `style_id` 与 `version`）。VLM 若漏字段则用默认空列表兜底，非法 param 由 pydantic 抛错。

- [ ] **Step 1: 写失败测试**

Create `backend/tests/test_template_parser.py`:

```python
import json

import pytest

from app.clients.vlm_client import VLMClient
from app.models import Template
from app.services.template_parser import TemplateParser


def _client_returning(payload: dict) -> VLMClient:
    return VLMClient(complete_fn=lambda prompt, images: json.dumps(payload))


def test_parse_builds_template_with_style_and_version():
    client = _client_returning({
        "prompt_text": "green ascii on black",
        "params": [{"name": "char_density", "type": "float",
                    "default": 0.7, "min": 0.0, "max": 1.0,
                    "description": "密度"}],
        "preserve": ["pose"],
    })
    parser = TemplateParser(vlm=client)

    tmpl = parser.parse(style_id="ascii", reference_images=[b"a", b"b"])

    assert isinstance(tmpl, Template)
    assert tmpl.style_id == "ascii"
    assert tmpl.version == 1
    assert tmpl.params[0].name == "char_density"
    assert tmpl.preserve == ["pose"]


def test_parse_tolerates_missing_optional_fields():
    client = _client_returning({"prompt_text": "just a style"})
    parser = TemplateParser(vlm=client)

    tmpl = parser.parse(style_id="minimal", reference_images=[b"a"])

    assert tmpl.params == []
    assert tmpl.preserve == []


def test_parse_rejects_empty_reference_images():
    parser = TemplateParser(vlm=_client_returning({"prompt_text": "x"}))
    with pytest.raises(ValueError):
        parser.parse(style_id="ascii", reference_images=[])
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_template_parser.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.services'`

- [ ] **Step 3: 写实现**

Create `backend/app/services/__init__.py` (empty).

Create `backend/app/services/template_parser.py`:

```python
from app.clients.vlm_client import VLMClient
from app.models import Template


class TemplateParser:
    def __init__(self, vlm: VLMClient):
        self._vlm = vlm

    def parse(self, style_id: str, reference_images: list[bytes]) -> Template:
        if not reference_images:
            raise ValueError("reference_images must not be empty")
        data = self._vlm.parse_template(reference_images)
        return Template(
            style_id=style_id,
            version=1,
            prompt_text=data.get("prompt_text", ""),
            params=data.get("params", []),
            preserve=data.get("preserve", []),
        )
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_template_parser.py -v`
Expected: PASS（3 passed）

- [ ] **Step 5: 提交**

```bash
cd backend && git add app/services/__init__.py app/services/template_parser.py tests/test_template_parser.py
git commit -m "feat: TemplateParser 编排服务"
```

---

## Task 7: FastAPI `/styles/{id}/parse` 接口

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/tests/conftest.py`
- Test: `backend/tests/test_api_parse.py`

**说明:** 接口接收 multipart 上传的参考图，跑 `TemplateParser`，返回 Template JSON。VLMClient 通过 FastAPI 依赖注入提供，测试用 `app.dependency_overrides` 注入 fake，从而不触网即可测通整条 HTTP 链路。

- [ ] **Step 1: 写失败测试**

Create `backend/tests/conftest.py`:

```python
import json

import pytest
from fastapi.testclient import TestClient

from app.clients.vlm_client import VLMClient
from app.main import app, get_vlm_client


@pytest.fixture
def fake_vlm_payload():
    return {
        "prompt_text": "green ascii on black",
        "params": [{"name": "char_density", "type": "float",
                    "default": 0.7, "min": 0.0, "max": 1.0,
                    "description": "密度"}],
        "preserve": ["pose"],
    }


@pytest.fixture
def client(fake_vlm_payload):
    fake = VLMClient(complete_fn=lambda prompt, images: json.dumps(fake_vlm_payload))
    app.dependency_overrides[get_vlm_client] = lambda: fake
    yield TestClient(app)
    app.dependency_overrides.clear()
```

Create `backend/tests/test_api_parse.py`:

```python
def test_parse_endpoint_returns_template(client):
    files = [
        ("references", ("a.png", b"\x89PNG-a", "image/png")),
        ("references", ("b.png", b"\x89PNG-b", "image/png")),
    ]
    resp = client.post("/styles/ascii/parse", files=files)

    assert resp.status_code == 200
    body = resp.json()
    assert body["style_id"] == "ascii"
    assert body["version"] == 1
    assert body["params"][0]["name"] == "char_density"
    assert body["preserve"] == ["pose"]


def test_parse_endpoint_rejects_no_files(client):
    resp = client.post("/styles/ascii/parse", files=[])
    assert resp.status_code == 422
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && uv run pytest tests/test_api_parse.py -v`
Expected: FAIL，`ModuleNotFoundError: No module named 'app.main'`

- [ ] **Step 3: 写实现**

Create `backend/app/main.py`:

```python
from fastapi import Depends, FastAPI, File, UploadFile

from app.clients.vlm_client import VLMClient
from app.models import Template
from app.services.template_parser import TemplateParser

app = FastAPI(title="LoRA Platform")


def get_vlm_client() -> VLMClient:
    # 真实 Claude transport 在 M2/M3 接线；此处占位，测试通过 override 注入 fake。
    def _not_configured(prompt: str, images: list[bytes]) -> str:
        raise RuntimeError("VLM transport not configured yet (wired in M2/M3)")

    return VLMClient(complete_fn=_not_configured)


@app.post("/styles/{style_id}/parse", response_model=Template)
def parse_style(
    style_id: str,
    references: list[UploadFile] = File(...),
    vlm: VLMClient = Depends(get_vlm_client),
) -> Template:
    images = [f.file.read() for f in references]
    parser = TemplateParser(vlm=vlm)
    return parser.parse(style_id=style_id, reference_images=images)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `cd backend && uv run pytest tests/test_api_parse.py -v`
Expected: PASS（2 passed）

- [ ] **Step 5: 全量测试 + 提交**

Run: `cd backend && uv run pytest -v`
Expected: 全部 PASS（约 21 passed）

```bash
cd backend && git add app/main.py tests/conftest.py tests/test_api_parse.py
git commit -m "feat: /styles/{id}/parse 接口，M0+M1 纵切片打通"
```

---

## 验收（本计划完成后可演示的东西）

- `uv run pytest -v` 全绿。
- `uv run uvicorn app.main:app --reload` 启动后，`POST /styles/ascii/parse` 上传参考图能返回结构化 `Template` JSON（需先接一个真实/桩 VLM transport；测试已用 fake 覆盖逻辑）。
- 交付了后续所有里程碑要用的地基：`config` / `storage` / `VLMClient` / `ImageEditClient` / `TemplateParser` / FastAPI app。

## 后续计划（各自独立成篇，非本计划范围）

- **M2 复刻**：接真实 fal transport 到 `ImageEditClient`；`reproducer` 服务 + 异步 job 队列；`/reproduce` 接口产 K 张候选。
- **M3 盲评**：`VLMClient.judge` + `evaluator`（两两盲评、Bradley-Terry 排序）。
- **M4 飞轮**：SQLite 持久化 + `preference_store` + 投票接口 + pair 导出。
- **M5 迭代**：调参重生成、单步二次编辑、轻量模板优化。
