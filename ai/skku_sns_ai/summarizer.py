from __future__ import annotations

from .config import AISettings, load_ai_settings
from .llm_client import ChatCompletionsClient


def _fallback_summary(title: str, content: str) -> str:
    clean_title = " ".join(title.split())
    clean_content = " ".join(content.split())
    first_sentence = clean_content.split(".")[0].strip()
    if not first_sentence:
        first_sentence = clean_title
    return f"{clean_title}\n{first_sentence[:90]}"


def summarize_notice(title: str, content: str, client=None, settings: AISettings | None = None) -> str:
    active_settings = settings or load_ai_settings()
    if not active_settings.uses_remote_llm:
        return _fallback_summary(title, content)

    llm = client or ChatCompletionsClient(active_settings)
    system_prompt = (
        "너는 성균관대학교 공지사항을 한국어로 요약하는 도우미다. "
        "학생이 바로 행동할 수 있도록 핵심 내용, 대상, 마감일을 1~3줄로 간결하게 정리해라."
    )
    user_prompt = f"제목: {title}\n본문: {content}"
    try:
        summary = llm.complete(system_prompt, user_prompt).strip()
    except Exception:
        return _fallback_summary(title, content)
    return summary or _fallback_summary(title, content)
