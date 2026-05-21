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
    assert "startup_refresh" in response.json()
    assert "thread_alive" in response.json()


def test_scheduler_runs_startup_refresh_in_background(monkeypatch):
    calls = []

    def fake_run_crawl_once():
        calls.append("run")
        return {"sources": 0, "fetched": 0, "added": 0, "updated": 0, "duplicates": 0, "errors": 0}

    class InlineThread:
        def __init__(self, target, name, daemon):
            self.target = target
            self.name = name
            self.daemon = daemon
            self.started = False

        def start(self):
            self.started = True
            self.target()

        def is_alive(self):
            return self.started

    monkeypatch.setattr(crawl_runner, "run_crawl_once", fake_run_crawl_once)
    monkeypatch.setattr(crawl_runner.threading, "Thread", InlineThread)
    monkeypatch.setattr(crawl_runner.time, "sleep", lambda _seconds: crawl_runner._state.update({"enabled": False}))
    monkeypatch.setitem(crawl_runner._state, "enabled", True)
    monkeypatch.setitem(crawl_runner._state, "startup_refresh", True)
    crawl_runner._thread = None

    crawl_runner.start_scheduler()

    assert calls == ["run"]
    assert crawl_runner.get_crawl_status()["last_result"]["sources"] == 0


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


def test_rebuild_notice_cache_clears_current_notice_cache():
    reset_state()
    before = len(list_notices())

    result = crawl_runner.rebuild_notice_cache(crawler=crawl_runner.CrawlerService(fetcher=lambda _url: "", max_items_per_source=0))

    assert result["cleared"] == before
    assert list_notices() == []
