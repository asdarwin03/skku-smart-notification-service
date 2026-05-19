from fastapi.testclient import TestClient

from app.services import crawl_runner
from app.main import app
from app.repository import reset_state


client = TestClient(app)


def setup_function():
    reset_state()


def auth_headers():
    response = client.post("/api/auth/login")
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_crawl_status_returns_scheduler_snapshot():
    response = client.get("/api/crawl/status", headers=auth_headers())

    assert response.status_code == 200
    assert "enabled" in response.json()
    assert "interval_seconds" in response.json()
    assert "last_run_at" in response.json()


def test_manual_crawl_endpoint_returns_summary(monkeypatch):
    def fake_run_crawl_once():
        return {"sources": 2, "fetched": 3, "added": 1, "updated": 1, "duplicates": 1, "errors": 0}

    monkeypatch.setattr(crawl_runner, "run_crawl_once", fake_run_crawl_once)

    response = client.post("/api/crawl/run", headers=auth_headers())

    assert response.status_code == 200
    body = response.json()
    assert {"sources", "fetched", "added", "updated", "duplicates", "errors"}.issubset(body)
