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
