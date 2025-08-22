import os
os.environ["AUTH_REQUIRED"] = "0"

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_example_domain():
    resp = client.get("/v1/metadata", params={"url": "https://example.com"})
    assert resp.status_code == 200
    data = resp.json()
    assert "Example Domain" in (data.get("title") or "")
