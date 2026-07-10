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
