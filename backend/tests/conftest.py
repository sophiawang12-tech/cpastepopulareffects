import json

import pytest
from fastapi.testclient import TestClient

from app.clients.vlm_client import VLMClient
from app.main import app, get_template_parser
from app.services.template_parser import TemplateParser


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
    understander = VLMClient(complete_fn=lambda prompt, images: "analysis: green ascii on black")
    distiller = VLMClient(complete_fn=lambda prompt, images: json.dumps(fake_vlm_payload))
    parser = TemplateParser(understander=understander, distiller=distiller)
    app.dependency_overrides[get_template_parser] = lambda: parser
    yield TestClient(app)
    app.dependency_overrides.clear()
