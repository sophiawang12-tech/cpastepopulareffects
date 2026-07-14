from fastapi.testclient import TestClient

from app.main import app


def test_cors_allows_frontend_origin():
    c = TestClient(app)
    r = c.get("/openapi.json", headers={"Origin": "http://localhost:3000"})
    assert r.headers.get("access-control-allow-origin") in (
        "http://localhost:3000",
        "*",
    )
