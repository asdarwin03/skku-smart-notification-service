from __future__ import annotations

import re
from difflib import SequenceMatcher

from ..models import NoticeView, User


def _normalize(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\b20\d{2}\b", " ", text)
    text = re.sub(r"[^0-9a-z가-힣]+", " ", text)
    return " ".join(text.split())


def _similarity(first: str, second: str) -> float:
    if not first or not second:
        return 0.0
    return SequenceMatcher(None, first, second).ratio()


def _is_duplicate(first: NoticeView, second: NoticeView) -> bool:
    first_title = _normalize(first.title)
    second_title = _normalize(second.title)
    if first_title and first_title == second_title:
        return True

    first_body = _normalize(first.content[:260])
    second_body = _normalize(second.content[:260])
    title_similarity = _similarity(first_title, second_title)
    body_similarity = _similarity(first_body, second_body)
    if title_similarity >= 0.86 and body_similarity >= 0.55:
        return True
    return bool(body_similarity >= 0.92 and first.posted_at == second.posted_at)


def _preferred_notice(first: NoticeView, second: NoticeView, user: User) -> NoticeView:
    first_source = first.source_id in user.subscribed_sources
    second_source = second.source_id in user.subscribed_sources
    if first_source != second_source:
        return first if first_source else second
    if first.posted_at != second.posted_at:
        return first if first.posted_at > second.posted_at else second
    return first if first.created_at <= second.created_at else second


def dedupe_notice_views(notices: list[NoticeView], user: User) -> list[NoticeView]:
    kept: list[NoticeView] = []
    for notice in notices:
        duplicate_index = next((index for index, kept_notice in enumerate(kept) if _is_duplicate(kept_notice, notice)), None)
        if duplicate_index is None:
            kept.append(notice)
            continue

        kept[duplicate_index] = _preferred_notice(kept[duplicate_index], notice, user)

    kept_ids = {notice.id for notice in kept}
    return [notice for notice in notices if notice.id in kept_ids]
