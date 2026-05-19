from __future__ import annotations

from fastapi import HTTPException

from .. import repository
from ..models import Notice, NoticeView, User
from .notice_service import to_notice_view


def _matches_token(notice: Notice, token: str) -> bool:
    term = token.strip()
    if not term:
        return True
    if term.startswith("#"):
        return term[1:] in notice.tags
    haystack = f"{notice.title} {notice.content} {' '.join(notice.tags)}".lower()
    return term.lower() in haystack


def _matches_query(notice: Notice, query: str) -> bool:
    or_groups = [group.strip() for group in query.split("|")]
    for group in or_groups:
        and_tokens = [token.strip() for token in group.split("&")]
        group_ok = True
        for token in and_tokens:
            if token.startswith("!"):
                group_ok = group_ok and not _matches_token(notice, token[1:])
            else:
                group_ok = group_ok and _matches_token(notice, token)
        if group_ok:
            return True
    return False


def search(user: User, query: str, source_id: str | None = None, deadline: str | None = None) -> list[NoticeView]:
    normalized = " ".join(query.split())
    if not normalized:
        raise HTTPException(status_code=400, detail="검색어를 입력해주세요.")
    results = []
    for notice in repository.list_notices():
        if notice.is_expired and not user.app_settings.show_expired:
            continue
        if source_id and notice.source_id != source_id:
            continue
        if deadline == "has_deadline" and notice.deadline is None:
            continue
        if _matches_query(notice, normalized):
            results.append(to_notice_view(notice, user))
    return sorted(results, key=lambda item: item.posted_at, reverse=True)
