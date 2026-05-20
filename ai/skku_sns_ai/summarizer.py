from __future__ import annotations

import re

from .config import AISettings, load_ai_settings
from .llm_client import ChatCompletionsClient


CATEGORY_PREFIX_RE = re.compile(r"^\s*(?:\[[^\]]+\]\s*)+")
YEAR_PREFIX_RE = re.compile(r"^\s*20\d{2}\s+")
DATE_RANGE_RE = re.compile(
    r"(?P<start>\d{1,2}[./-]\d{1,2}(?:\([^)]+\))?)\s*(?:~|-|부터)\s*"
    r"(?P<end>\d{1,2}[./-]\d{1,2}(?:\([^)]+\))?)(?:\s*(?P<time>\d{1,2}:\d{2}))?"
)
DATE_UNTIL_RE = re.compile(r"(?P<date>\d{1,2}월\s*\d{1,2}일|\d{1,2}[./-]\d{1,2})(?:까지|마감)")


def _clean(text: str) -> str:
    return " ".join(text.split())


def _topic_from_title(title: str) -> str:
    topic = CATEGORY_PREFIX_RE.sub("", _clean(title))
    topic = YEAR_PREFIX_RE.sub("", topic).strip()
    return topic or _clean(title)


def _compact_range(match: re.Match[str]) -> str:
    start = match.group("start").replace(" ", "")
    end = match.group("end").replace(" ", "")
    time = f" {match.group('time')}" if match.group("time") else ""
    return f"{start}~{end}{time}"


def _fallback_summary(title: str, content: str) -> str:
    topic = _topic_from_title(title)
    clean_content = _clean(content)

    range_match = DATE_RANGE_RE.search(clean_content)
    if range_match:
        period = _compact_range(range_match)
        action = "지원" if any(word in title + content for word in ["채용", "모집", "지원"]) else "신청"
        return f"{topic}은 {period}까지 {action}할 수 있습니다."

    until_match = DATE_UNTIL_RE.search(clean_content)
    if until_match:
        deadline = until_match.group("date").replace(" ", "")
        action = "지원" if any(word in title + content for word in ["채용", "모집", "지원"]) else "신청"
        return f"{topic}은 {deadline}까지 {action}할 수 있습니다."

    first_sentence = re.split(r"(?<=[.!?。])\s+", clean_content)[0].strip()
    if first_sentence:
        return first_sentence[:100]
    return topic[:100]


def summarize_notice(title: str, content: str, client=None, settings: AISettings | None = None) -> str:
    active_settings = settings or load_ai_settings()
    if not active_settings.uses_remote_llm:
        return _fallback_summary(title, content)

    llm = client or ChatCompletionsClient(active_settings)
    system_prompt = (
        "너는 성균관대학교 공지사항을 한국어로 요약하는 도우미다. "
        "제목을 반복하지 말고 학생이 바로 판단할 수 있는 핵심 정보만 추려라. "
        "모집/신청 기간, 대상, 해야 할 행동, 장소가 있으면 우선 포함하고 1~2문장으로 간결하게 정리해라."
    )
    user_prompt = f"제목: {title}\n본문: {content}"
    try:
        summary = llm.complete(system_prompt, user_prompt).strip()
    except Exception:
        return _fallback_summary(title, content)
    return summary or _fallback_summary(title, content)
