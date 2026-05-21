from __future__ import annotations

import json
import re

from .config import AISettings, load_ai_settings
from .llm_client import ChatCompletionsClient

KEYWORDS = {
    "장학금": ["장학", "등록금", "지원금"],
    "취업·인턴": ["취업", "인턴", "채용", "커리어"],
    "교환학생": ["교환학생", "교환 학생", "파견 교환", "교환 파견", "해외 파견 교환"],
    "연구·학술": ["연구", "학술", "논문"],
    "AI": ["AI", "LLM", "RAG", "인공지능", "머신러닝", "딥러닝"],
    "세미나": ["세미나", "특강", "강연"],
    "행사·공모전": ["행사", "공모전", "대회", "캠프"],
    "학사·수강": ["학사", "수강", "수업", "졸업"],
}


def _fallback_tags(title: str, content: str, known_tags: list[str]) -> list[str]:
    text = f"{title} {content}".lower()
    selected = []
    for tag in known_tags:
        terms = KEYWORDS.get(tag, [tag])
        if any(_term_matches(text, term) for term in terms):
            selected.append(tag)
    if selected:
        return selected[:4]
    return ["학사·수강"] if "학사·수강" in known_tags else []


def _term_matches(text: str, term: str) -> bool:
    normalized = term.lower()
    if normalized in {"ai", "llm", "rag"}:
        return re.search(rf"(?<![a-z0-9]){re.escape(normalized)}(?![a-z0-9])", text) is not None
    return normalized in text


def _parse_tag_response(response: str, known_tags: list[str]) -> list[str]:
    known = set(known_tags)
    try:
        parsed = json.loads(response)
    except json.JSONDecodeError:
        parsed = [part.strip().lstrip("#") for part in response.replace("\n", ",").split(",")]
    if not isinstance(parsed, list):
        return []
    selected = []
    for item in parsed:
        tag = str(item).strip().lstrip("#")
        if tag in known and tag not in selected:
            selected.append(tag)
    return selected[:4]


def classify_tags(title: str, content: str, known_tags: list[str], client=None, settings: AISettings | None = None) -> list[str]:
    active_settings = settings or load_ai_settings()
    if not active_settings.uses_remote_llm:
        return _fallback_tags(title, content, known_tags)

    llm = client or ChatCompletionsClient(active_settings)
    system_prompt = (
        "너는 성균관대학교 공지사항 태그 분류기다. "
        "반드시 제공된 태그 목록에서만 고르고, JSON 배열만 출력해라."
    )
    user_prompt = f"가능한 태그: {known_tags}\n제목: {title}\n본문: {content}"
    try:
        selected = _parse_tag_response(llm.complete(system_prompt, user_prompt), known_tags)
    except Exception:
        selected = []
    return selected or _fallback_tags(title, content, known_tags)
