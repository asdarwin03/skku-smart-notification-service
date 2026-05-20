from __future__ import annotations

import os
import threading
import time
from datetime import datetime

from dotenv import load_dotenv

from .. import repository
from .crawler_service import CrawlerService

load_dotenv()

_state = {
    "enabled": os.getenv("CRAWLER_ENABLED", "false").lower() == "true",
    "interval_seconds": int(os.getenv("CRAWLER_INTERVAL_SECONDS", "3600")),
    "last_run_at": None,
    "last_result": None,
    "running": False,
}
_thread: threading.Thread | None = None


def run_crawl_once(crawler: CrawlerService | None = None) -> dict:
    service = crawler or CrawlerService(max_items_per_source=int(os.getenv("CRAWLER_MAX_ITEMS_PER_SOURCE", "10")))
    summary = {"sources": 0, "fetched": 0, "added": 0, "updated": 0, "duplicates": 0, "errors": 0}
    for source in repository.list_sources():
        if not source.crawl_url:
            continue
        summary["sources"] += 1
        try:
            crawled = service.crawl_source(source)
            summary["fetched"] += len(crawled)
            result = repository.upsert_crawled_notices(crawled)
            summary["added"] += result["added"]
            summary["updated"] += result["updated"]
            summary["duplicates"] += result["duplicates"]
        except Exception:
            summary["errors"] += 1
    _state["last_run_at"] = datetime.now().isoformat(timespec="seconds")
    _state["last_result"] = summary
    return summary


def rebuild_notice_cache(crawler: CrawlerService | None = None) -> dict:
    cleared = repository.clear_notice_cache()
    summary = run_crawl_once(crawler)
    return {"cleared": cleared, **summary}


def get_crawl_status() -> dict:
    return dict(_state)


def _loop() -> None:
    while _state["enabled"]:
        _state["running"] = True
        run_crawl_once()
        _state["running"] = False
        time.sleep(_state["interval_seconds"])


def start_scheduler() -> None:
    global _thread
    if not _state["enabled"]:
        return
    if _thread and _thread.is_alive():
        return
    _thread = threading.Thread(target=_loop, name="skku-notice-crawler", daemon=True)
    _thread.start()
