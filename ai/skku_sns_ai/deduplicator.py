from __future__ import annotations

import json
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .config import AISettings, load_ai_settings
from .llm_client import ChatCompletionsClient


@dataclass(frozen=True)
class SimilarityResult:
    is_duplicate: bool
    score: float
    reason: str = "local similarity"


def _normalize(text: str) -> str:
    lowered = text.lower()
    without_year = re.sub(r"\b20\d{2}\b", " ", lowered)
    compact = re.sub(r"[^0-9a-z가-힣]+", " ", without_year)
    return " ".join(compact.split())


def _local_score(first: dict, second: dict) -> float:
    first_text = _normalize(f"{first.get('title', '')} {first.get('content', '')[:400]}")
    second_text = _normalize(f"{second.get('title', '')} {second.get('content', '')[:400]}")
    return SequenceMatcher(None, first_text, second_text).ratio()


def _parse_llm_response(response: str) -> SimilarityResult | None:
    try:
        payload = json.loads(response)
    except json.JSONDecodeError:
        lowered = response.lower()
        if "true" in lowered or "yes" in lowered or "same" in lowered:
            return SimilarityResult(True, 0.85, "llm text response")
        return None
    if not isinstance(payload, dict):
        return None
    score = float(payload.get("score", 0.0))
    return SimilarityResult(bool(payload.get("is_duplicate")), score, "llm judgment")


def are_similar_notices(
    first: dict,
    second: dict,
    client=None,
    settings: AISettings | None = None,
    threshold: float = 0.72,
) -> SimilarityResult:
    active_settings = settings or load_ai_settings()
    if active_settings.uses_remote_llm or client is not None:
        llm = client or ChatCompletionsClient(active_settings)
        system_prompt = (
            "너는 대학 공지사항 중복 판정기다. 두 공지가 같은 행사/모집/안내를 가리키면 "
            'JSON으로만 {"is_duplicate": true|false, "score": 0.0~1.0} 형식으로 답해라.'
        )
        user_prompt = f"공지 A: {first}\n공지 B: {second}"
        try:
            parsed = _parse_llm_response(llm.complete(system_prompt, user_prompt))
            if parsed is not None:
                return parsed
        except Exception:
            pass

    score = _local_score(first, second)
    return SimilarityResult(score >= threshold, score)
