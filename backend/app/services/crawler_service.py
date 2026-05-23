from __future__ import annotations

import hashlib
import re
from datetime import date, datetime
from urllib.parse import parse_qs, urljoin, urlparse

import httpx
from bs4 import BeautifulSoup, NavigableString

from ..models import CrawledNotice, Source


DATE_RE = re.compile(r"(20\d{2})[.\-/년]\s*(\d{1,2})[.\-/월]\s*(\d{1,2})")
FULL_DATE_RE = re.compile(r"(?P<year>20\d{2})[.\-/년]\s*(?P<month>\d{1,2})[.\-/월]\s*(?P<day>\d{1,2})")
SHORT_DATE_RE = re.compile(
    r"(?<!\d)(?P<month>\d{1,2})\s*[./월]\s*(?P<day>\d{1,2})"
    r"(?:\s*일)?(?:\s*\([^)]+\))?(?:\s*(?P<time>\d{1,2}:\d{2}))?"
)
URL_RE = re.compile(r"https?://[^\s<>()]+")
CONTENT_SELECTORS = [
    ".board_view .board-write-box dd",
    ".board-write-box dd",
    ".board-view-content-wrap",
    ".board-view-content",
    ".view-content",
    ".board_view_content",
    ".viewCont",
    "article",
]
ALLOWED_TAGS = {
    "a",
    "b",
    "blockquote",
    "br",
    "caption",
    "div",
    "em",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "hr",
    "i",
    "img",
    "li",
    "ol",
    "p",
    "span",
    "strong",
    "table",
    "tbody",
    "td",
    "tfoot",
    "th",
    "thead",
    "tr",
    "u",
    "ul",
}
ALLOWED_ATTRS = {"class", "href", "src", "alt", "title", "target", "rel", "colspan", "rowspan"}
TEXT_CONTAINER_TAGS = {"div", "blockquote"}
TEXT_STRUCTURED_TAGS = {"a", "b", "caption", "em", "h1", "h2", "h3", "h4", "h5", "h6", "i", "li", "p", "span", "strong", "td", "th", "u"}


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


def _safe_date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _extract_deadline(title: str, content: str, posted_at: date) -> date | None:
    title_deadline = _date_after_range_marker(_clean(title), posted_at)
    if title_deadline:
        return title_deadline

    content_deadline = _date_after_range_marker(_clean(content), posted_at)
    if content_deadline:
        return content_deadline

    text = _clean(f"{title} {content}")
    candidates: list[tuple[int, date]] = []
    deadline_words = ["마감", "신청 마감", "지원 마감", "접수 마감", "제출 마감", "모집기간", "모집 기간", "신청기간", "신청 기간", "접수기간", "접수 기간", "지원기간", "지원 기간", "제출기간", "제출 기간"]

    for match in FULL_DATE_RE.finditer(text):
        parsed = _safe_date(int(match.group("year")), int(match.group("month")), int(match.group("day")))
        if parsed:
            candidates.append((match.start(), parsed))

    for match in SHORT_DATE_RE.finditer(text):
        parsed = _safe_date(posted_at.year, int(match.group("month")), int(match.group("day")))
        if parsed:
            candidates.append((match.start(), parsed))

    if not candidates:
        return None

    relevant = []
    for position, parsed in candidates:
        window = text[max(0, position - 35) : min(len(text), position + 45)]
        if any(word in window for word in deadline_words):
            relevant.append((position, parsed))

    if not relevant:
        return None
    return max(relevant, key=lambda item: item[0])[1]


def _date_after_range_marker(text: str, posted_at: date) -> date | None:
    marker_match = re.search(r"~|\s-\s|부터", text)
    if not marker_match:
        return None
    context = text[max(0, marker_match.start() - 45) : min(len(text), marker_match.end() + 45)]
    deadline_words = ["마감", "모집기간", "모집 기간", "신청기간", "신청 기간", "접수기간", "접수 기간", "지원기간", "지원 기간", "제출기간", "제출 기간"]
    if not any(word in context for word in deadline_words):
        return None
    after_marker = text[marker_match.end() : marker_match.end() + 40]
    full_match = FULL_DATE_RE.search(after_marker)
    if full_match:
        return _safe_date(int(full_match.group("year")), int(full_match.group("month")), int(full_match.group("day")))
    short_match = SHORT_DATE_RE.search(after_marker)
    if short_match:
        return _safe_date(posted_at.year, int(short_match.group("month")), int(short_match.group("day")))
    return None


def _extract_board_view_title(soup: BeautifulSoup) -> str:
    title_cell = soup.select_one(".board_view thead th")
    if not title_cell:
        return ""

    parts = []
    for selector in [".category", ".ellipsis"]:
        node = title_cell.select_one(selector)
        if node:
            text = _clean(node.get_text(" "))
            if text:
                parts.append(text)
    if parts:
        return " ".join(parts)

    fragment = BeautifulSoup(str(title_cell), "html.parser")
    for node in fragment.select(".date, input"):
        node.decompose()
    return _clean(fragment.get_text(" "))


def _extract_title_from_page_title(soup: BeautifulSoup) -> str:
    if not soup.title:
        return ""
    page_title = _clean(soup.title.get_text(" "))
    match = re.search(r"공지사항\s*게시판읽기\s*\(\s*(.*?)\s*\)\s*\|", page_title)
    if match:
        return _clean(match.group(1))
    return page_title


def _extract_title(soup: BeautifulSoup) -> str:
    board_view_title = _extract_board_view_title(soup)
    if board_view_title:
        return board_view_title

    for selector in [".board-view-title", ".view-title", ".board-view-title-wrap h4", "h4", "h3"]:
        node = soup.select_one(selector)
        if node:
            title = _clean(node.get_text(" "))
            if title:
                return title
    page_title = _extract_title_from_page_title(soup)
    if page_title:
        return page_title
    return "제목 없는 공지"


def _extract_content(soup: BeautifulSoup) -> str:
    for selector in CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node:
            content = _clean(node.get_text(" "))
            if content:
                return content
    body = soup.body or soup
    return _clean(body.get_text(" "))


def _content_node(soup: BeautifulSoup):
    for selector in CONTENT_SELECTORS:
        node = soup.select_one(selector)
        if node:
            return node
    return soup.body or soup


def _sanitize_content_html(node, base_url: str) -> str:
    fragment = BeautifulSoup(str(node), "html.parser")
    _format_pre_blocks(fragment)
    for tag in list(fragment.find_all(True)):
        if tag.name not in ALLOWED_TAGS:
            tag.unwrap()
            continue
        for attr in list(tag.attrs):
            if attr not in ALLOWED_ATTRS:
                del tag.attrs[attr]
                continue
            if attr in {"href", "src"}:
                value = tag.get(attr)
                if not value:
                    del tag.attrs[attr]
                    continue
                absolute = urljoin(base_url, value)
                if urlparse(absolute).scheme not in {"http", "https"}:
                    del tag.attrs[attr]
                    continue
                tag.attrs[attr] = absolute
        if tag.name == "a":
            tag.attrs["target"] = "_blank"
            tag.attrs["rel"] = "noopener noreferrer"
    _wrap_loose_text_lines(fragment)
    return str(fragment)


def _format_pre_blocks(fragment: BeautifulSoup) -> None:
    for pre in list(fragment.find_all("pre")):
        wrapper = fragment.new_tag("div")
        wrapper.attrs["class"] = "skku-preformatted-notice"
        raw_lines = str(pre.get_text()).replace("\r", "\n").split("\n")
        lines = [_clean(line) for line in raw_lines]
        lines = [line for line in lines if line]
        for line in lines:
            paragraph = fragment.new_tag("p")
            _append_linkified_text(fragment, paragraph, line)
            wrapper.append(paragraph)
        pre.replace_with(wrapper)


def _append_linkified_text(fragment: BeautifulSoup, parent, text: str) -> None:
    cursor = 0
    for match in URL_RE.finditer(text):
        if match.start() > cursor:
            parent.append(NavigableString(text[cursor : match.start()]))
        url = match.group(0).rstrip(".,")
        trailing = match.group(0)[len(url) :]
        anchor = fragment.new_tag("a", href=url)
        anchor.string = url
        parent.append(anchor)
        if trailing:
            parent.append(NavigableString(trailing))
        cursor = match.end()
    if cursor < len(text):
        parent.append(NavigableString(text[cursor:]))


def _wrap_loose_text_lines(fragment: BeautifulSoup) -> None:
    for text_node in list(fragment.find_all(string=True)):
        if not isinstance(text_node, NavigableString):
            continue
        parent = text_node.parent
        if not parent or parent.name in TEXT_STRUCTURED_TAGS:
            continue
        if parent.name not in TEXT_CONTAINER_TAGS and parent.name is not None:
            continue
        raw = str(text_node)
        if not raw.strip():
            text_node.extract()
            continue
        lines = [_clean(line) for line in raw.replace("\r", "\n").split("\n")]
        lines = [line for line in lines if line]
        if not lines:
            text_node.extract()
            continue
        for line in lines:
            paragraph = fragment.new_tag("p")
            paragraph.string = line
            text_node.insert_before(paragraph)
        text_node.extract()


def parse_notice_detail(html: str, source_id: str, source_url: str) -> CrawledNotice:
    soup = BeautifulSoup(html, "html.parser")
    title = _extract_title(soup)
    content = _extract_content(soup)
    content_html = _sanitize_content_html(_content_node(soup), source_url)
    posted_at = _extract_date(_clean(soup.get_text(" ")))
    deadline = _extract_deadline(title, content, posted_at)
    return CrawledNotice(
        id=_notice_id(source_id, source_url, title),
        source_id=source_id,
        title=title,
        content=content,
        content_html=content_html,
        source_url=source_url,
        posted_at=posted_at,
        deadline=deadline,
    )


class CrawlerService:
    def __init__(self, fetcher=None, max_items_per_source: int = 10):
        self.fetcher = fetcher or self._fetch
        self.max_items_per_source = max_items_per_source

    def _fetch(self, url: str) -> str:
        response = httpx.get(url, timeout=15.0, follow_redirects=True, headers={"User-Agent": "SKKU-SNS-crawler/1.0"})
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
