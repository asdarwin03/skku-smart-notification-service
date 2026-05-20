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
TARGET_RE = re.compile(r"(?:대상|지원\s*대상)\s*[:：]\s*(?P<target>.*?)(?=\s*(?:신청\s*기간|모집\s*기간|기간|제출|신청|$))")
ACTION_RE = re.compile(r"(?P<action>[^.。!?]*?(?:제출|신청|지원|등록|확인|참석|접수)[^。.!?]*?)(?:[.。!?]|$)")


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


def _action_verb(title: str, content: str) -> str:
    text = title + " " + content
    if any(word in text for word in ["채용", "지원"]):
        return "지원"
    if any(word in text for word in ["제출", "서류"]):
        return "제출"
    if "참석" in text:
        return "참석"
    return "신청"


def _extract_target(content: str) -> str | None:
    match = TARGET_RE.search(content)
    if not match:
        return None
    target = _clean(match.group("target")).strip(" .。")
    return target or None


def _extract_action(title: str, content: str, period: str | None) -> str:
    action_source = re.sub(r"(?:신청\s*기간|모집\s*기간|기간)\s*[:：]?\s*\d{1,2}[./-]\d{1,2}.*?(?=\s*(?:제출|신청|지원|등록|확인|참석|접수|$))", "", content)
    action_source = re.sub(r"(?:대상|지원\s*대상)\s*[:：]\s*.*?(?=\s*(?:제출|신청|지원|등록|확인|참석|접수|$))", "", action_source)
    action_match = ACTION_RE.search(action_source)
    if action_match:
        action = _clean(action_match.group("action")).strip(" .。")
        action = re.sub(r"^(?:대상|신청\s*기간|모집\s*기간)\s*[:：]\s*", "", action).strip()
        if action and "기간" not in action:
            return action.replace("하세요", "").strip()
    verb = _action_verb(title, content)
    return f"기간 내 {verb}" if period else f"공지 내용 확인 후 {verb}"


def _structured_lines(topic: str, content: str, period: str | None = None, deadline: str | None = None) -> list[str]:
    clean_content = _clean(content)
    lines = [f"핵심: {topic}"]
    target = _extract_target(clean_content)
    if target:
        lines.append(f"대상: {target}")
    if period:
        lines.append(f"기간: {period}")
    elif deadline:
        lines.append(f"마감: {deadline}")
    action = _extract_action(topic, clean_content, period or deadline)
    if action:
        lines.append(f"할 일: {action}")
    elif clean_content:
        lines.append(f"내용: {clean_content[:100]}")
    return lines[:5]


def _fallback_summary(title: str, content: str) -> str:
    topic = _topic_from_title(title)
    clean_content = _clean(content)

    range_match = DATE_RANGE_RE.search(clean_content)
    if range_match:
        period = _compact_range(range_match)
        return "\n".join(_structured_lines(topic, clean_content, period=period))

    until_match = DATE_UNTIL_RE.search(clean_content)
    if until_match:
        deadline = until_match.group("date").replace(" ", "")
        return "\n".join(_structured_lines(topic, clean_content, deadline=deadline))

    first_sentence = re.split(r"(?<=[.!?。])\s+", clean_content)[0].strip()
    if first_sentence:
        return f"핵심: {topic}\n내용: {first_sentence[:100]}"
    return f"핵심: {topic[:100]}"


def summarize_notice(title: str, content: str, client=None, settings: AISettings | None = None) -> str:
    active_settings = settings or load_ai_settings()
    if not active_settings.uses_remote_llm:
        return _fallback_summary(title, content)

    llm = client or ChatCompletionsClient(active_settings)
    system_prompt = (
        "너는 성균관대학교 공지사항을 한국어로 요약하는 도우미다. "
        "단순히 원문을 짧게 줄이지 말고, 학생이 읽기 쉽게 구조화해라. "
        "제목을 반복하지 말고 원문에서 핵심 정보만 추려 다음 라벨 중 필요한 항목으로 작성해라: "
        "핵심:, 대상:, 기간:, 마감:, 장소:, 할 일:, 유의:. "
        "각 항목은 한 줄로 쓰고, 불필요한 항목은 생략하며, 총 3~5줄 이내로 간결하게 정리해라."
    )
    user_prompt = f"제목: {title}\n본문: {content}"
    try:
        summary = llm.complete(system_prompt, user_prompt).strip()
    except Exception:
        return _fallback_summary(title, content)
    return summary or _fallback_summary(title, content)
