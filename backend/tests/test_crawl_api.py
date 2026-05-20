from fastapi.testclient import TestClient

from app.services import crawl_runner
from app.main import app
from app.repository import list_notices, reset_state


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


def test_rebuild_crawl_endpoint_clears_then_recrawls(monkeypatch):
    def fake_rebuild_notice_cache():
        return {"sources": 2, "fetched": 2, "added": 2, "updated": 0, "duplicates": 0, "errors": 0, "cleared": 8}

    monkeypatch.setattr(crawl_runner, "rebuild_notice_cache", fake_rebuild_notice_cache)

    response = client.post("/api/crawl/rebuild", headers=auth_headers())

    assert response.status_code == 200
    assert response.json()["cleared"] == 8


def test_rebuild_notice_cache_replaces_seed_notices_with_crawled_items():
    reset_state()
    before = len(list_notices())

    result = crawl_runner.rebuild_notice_cache(crawler=crawl_runner.CrawlerService(fetcher=lambda _url: "", max_items_per_source=0))

    assert result["cleared"] == before
    assert list_notices() == []
