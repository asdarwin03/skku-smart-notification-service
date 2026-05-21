from __future__ import annotations

import re
from pathlib import Path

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
CAUTION_RE = re.compile(r"(?:유의|주의|참고|비고)\s*[:：]\s*(?P<caution>.*)$")
APPLICATION_PERIOD_WORDS = ["신청기간", "신청 기간", "모집기간", "모집 기간", "접수기간", "접수 기간", "지원기간", "지원 기간", "제출기간", "제출 기간"]
SUMMARY_LABELS = "핵심|대상|신청기간|신청|제출|지원방법|참석|확인|유의"
SUMMARY_PROMPT_PATH = Path(__file__).resolve().parent / "prompts" / "notice_summary.md"


def load_summary_prompt() -> str:
    return SUMMARY_PROMPT_PATH.read_text(encoding="utf-8")


def normalize_summary_format(summary: str) -> str:
    normalized = re.sub(rf"\s+({SUMMARY_LABELS}|할일)\s*:", r"\n\1:", summary.strip()).lstrip()
    lines = []
    for line in normalized.splitlines():
        match = re.match(rf"^({SUMMARY_LABELS}|할일)\s*:\s*(?:\[(.*)\]|(.+))\s*$", line.strip())
        if not match:
            continue
        label = "확인" if match.group(1) == "할일" else match.group(1)
        value = (match.group(2) or match.group(3) or "").strip()
        lines.append(f"{label}: [{value}]")
    return "\n".join(lines) if lines else summary.strip()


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


def _has_application_period_context(text: str, position: int) -> bool:
    window = text[max(0, position - 45) : min(len(text), position + 30)]
    return any(word in window for word in APPLICATION_PERIOD_WORDS)


def _extract_application_period(content: str) -> str | None:
    for match in DATE_RANGE_RE.finditer(content):
        if _has_application_period_context(content, match.start()):
            return _compact_range(match)
    return None


def _extract_application_deadline(content: str) -> str | None:
    for match in DATE_UNTIL_RE.finditer(content):
        if _has_application_period_context(content, match.start()) or re.search(r"(신청|지원|접수|제출|마감)", content[max(0, match.start() - 35) : match.end() + 15]):
            return match.group("date").replace(" ", "")
    return None


def _action_verb(title: str, content: str) -> str:
    text = title + " " + content
    if any(word in text for word in ["채용", "지원"]):
        return "지원"
    if any(word in text for word in ["제출", "서류"]):
        return "제출"
    if "참석" in text:
        return "참석"
    return "신청"


def _action_label(title: str, content: str, action: str, period: str | None = None) -> str:
    text = f"{title} {content} {action}"
    if action == "공지 내용 확인":
        return "확인"
    if "제출" in text or "서류" in text:
        return "제출"
    if any(word in text for word in ["채용", "지원서", "지원"]):
        return "지원방법"
    if period and re.search(r"(신청\s*기간|모집\s*기간|접수\s*기간)", content):
        return "신청기간"
    if "신청" in text or "forms.gle" in text or "form" in text:
        return "신청"
    if "참석" in text:
        return "참석"
    return "확인"


def _explicit_application_info(content: str) -> str | None:
    clean = _clean(content)
    match = re.search(
        r"(?:신청|지원|접수)\s*[:：]\s*(?P<info>.*?)(?=\s*(?:유의|주의|참고|비고)\s*[:：]|$)",
        clean,
    )
    if match:
        return match.group("info").strip(" .。")
    url_match = re.search(r"(https?://\S+|www\.\S+)", clean)
    if url_match:
        return f"링크에서 신청: {url_match.group(1)}"
    return None


def _extract_target(content: str) -> str | None:
    match = TARGET_RE.search(content)
    if not match:
        return None
    target = _clean(match.group("target")).strip(" .。")
    return target or None


def _extract_action(title: str, content: str, period: str | None) -> str:
    explicit = _explicit_application_info(content)
    if explicit:
        return explicit
    action_source = CAUTION_RE.sub("", content)
    action_source = action_source.replace(title, "")
    action_source = re.sub(r"(?:신청\s*기간|모집\s*기간|기간)\s*[:：]?\s*\d{1,2}[./-]\d{1,2}.*?(?=\s*(?:제출|신청|지원|등록|확인|참석|접수|$))", "", action_source)
    action_source = re.sub(r"(?:대상|지원\s*대상)\s*[:：]\s*.*?(?=\s*(?:제출|신청|지원|등록|확인|참석|접수|$))", "", action_source)
    action_match = ACTION_RE.search(action_source)
    if action_match:
        action = _clean(action_match.group("action")).strip(" .。")
        action = re.sub(r"^(?:대상|신청\s*기간|모집\s*기간)\s*[:：]\s*", "", action).strip()
        action = re.sub(r"^(?:모집|채용)\s+", "", action).strip()
        if action and "기간" not in action:
            if "확인" in action and not any(word in action for word in ["신청", "지원", "접수", "제출", "등록"]):
                return "공지 내용 확인"
            return action.replace("하세요", "").strip()
    if "확인" in content:
        return "공지 내용 확인"
    verb = _action_verb(title, content)
    return f"기간 내 {verb}" if period else f"공지 내용 확인 후 {verb}"


def _extract_caution(content: str) -> str:
    match = CAUTION_RE.search(content)
    if not match:
        return "해당 없음"
    caution = _clean(match.group("caution")).strip(" .。")
    return caution or "해당 없음"


def _structured_lines(topic: str, content: str, period: str | None = None, deadline: str | None = None) -> list[str]:
    clean_content = _clean(content)
    lines = [f"핵심: [{topic}]"]
    target = _extract_target(clean_content)
    lines.append(f"대상: [{target or '해당 공지 확인'}]")
    action = _extract_action(topic, clean_content, period or deadline)
    if action.startswith("기간 내 "):
        action = action.replace("기간 내 ", "", 1)
    if period:
        action = f"{period}까지 {action}" if not action.startswith(period) else action
    elif deadline:
        action = f"{deadline}까지 {action}" if not action.startswith(deadline) else action
    label = _action_label(topic, clean_content, action, period)
    lines.append(f"{label}: [{action}]")
    lines.append(f"유의: [{_extract_caution(clean_content)}]")
    return lines


def _fallback_summary(title: str, content: str) -> str:
    topic = _topic_from_title(title)
    clean_content = _clean(content)

    period = _extract_application_period(clean_content)
    if period:
        return "\n".join(_structured_lines(topic, clean_content, period=period))

    deadline = _extract_application_deadline(clean_content)
    if deadline:
        return "\n".join(_structured_lines(topic, clean_content, deadline=deadline))

    if _explicit_application_info(clean_content):
        return "\n".join(_structured_lines(topic, clean_content))

    first_sentence = re.split(r"(?<=[.!?。])\s+", clean_content)[0].strip()
    if first_sentence:
        action = _extract_action(topic, clean_content, None)
        label = _action_label(title, clean_content, action)
        return f"핵심: [{topic}]\n대상: [해당 공지 확인]\n{label}: [{action}]\n유의: [{first_sentence[:100]}]"
    return f"핵심: [{topic[:100]}]\n대상: [해당 공지 확인]\n확인: [공지 내용 확인]\n유의: [해당 없음]"


def summarize_notice(title: str, content: str, client=None, settings: AISettings | None = None) -> str:
    active_settings = settings or load_ai_settings()
    if not active_settings.uses_remote_llm:
        return _fallback_summary(title, content)

    llm = client or ChatCompletionsClient(active_settings)
    system_prompt = load_summary_prompt()
    user_prompt = f"제목: {title}\n본문: {content}"
    try:
        summary = llm.complete(system_prompt, user_prompt).strip()
    except Exception:
        return _fallback_summary(title, content)
    return normalize_summary_format(summary) if summary else _fallback_summary(title, content)
