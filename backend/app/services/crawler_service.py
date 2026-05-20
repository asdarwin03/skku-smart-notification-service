from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from urllib.parse import parse_qs, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from ..models import CrawledNotice, Source


DATE_RE = re.compile(r"(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _notice_id(source_id: str, source_url: str, title: str) -> str:
    digest = hashlib.sha1(f"{source_id}:{source_url}:{title}".encode("utf-8")).hexdigest()[:12]
    return f"crawl-{digest}"


def parse_notice_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    links = []
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        text = _clean(anchor.get_text(" "))
        if "mode=view" not in href:
            continue
        query = parse_qs(urlparse(urljoin(base_url, href)).query)
        has_article_key = "articleNo" in query or "itemId" in query or "viewBoardId" in query
        if not has_article_key:
            continue
        absolute = urljoin(base_url, href)
        if absolute not in links and text:
            links.append(absolute)
    return links


def _extract_date(text: str) -> date:
    match = DATE_RE.search(text)
    if not match:
        return date.today()
    return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))


def _extract_title(soup: BeautifulSoup) -> str:
    for selector in ["h4", "h3", ".board-view-title", ".view-title", "title"]:
        node = soup.select_one(selector)
        if node:
            title = _clean(node.get_text(" "))
            if title:
                return title
    return "제목 없는 공지"


def _extract_content(soup: BeautifulSoup) -> str:
    for selector in [".board-view-content-wrap", ".board-view-content", ".view-content", ".board_view_content", ".viewCont", "article"]:
        node = soup.select_one(selector)
        if node:
            content = _clean(node.get_text(" "))
            if content:
                return content
    body = soup.body or soup
    return _clean(body.get_text(" "))


def parse_notice_detail(html: str, source_id: str, source_url: str) -> CrawledNotice:
    soup = BeautifulSoup(html, "html.parser")
    title = _extract_title(soup)
    content = _extract_content(soup)
    posted_at = _extract_date(_clean(soup.get_text(" ")))
    return CrawledNotice(
        id=_notice_id(source_id, source_url, title),
        source_id=source_id,
        title=title,
        content=content,
        source_url=source_url,
        posted_at=posted_at,
    )


class CrawlerService:
    def __init__(self, fetcher=None, max_items_per_source: int = 10):
        self.fetcher = fetcher or self._fetch
        self.max_items_per_source = max_items_per_source

    def _fetch(self, url: str) -> str:
        response = httpx.get(url, timeout=15.0, follow_redirects=True, headers={"User-Agent": "SKKU-SNS-demo-crawler/1.0"})
        response.raise_for_status()
        return response.text

    def crawl_source(self, source: Source) -> list[CrawledNotice]:
        list_html = self.fetcher(source.crawl_url)
        detail_urls = parse_notice_links(list_html, source.crawl_url)[: self.max_items_per_source]
        crawled = []
        for detail_url in detail_urls:
            try:
                crawled.append(parse_notice_detail(self.fetcher(detail_url), source.id, detail_url))
            except Exception:
                continue
        return crawled
