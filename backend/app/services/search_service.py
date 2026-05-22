from __future__ import annotations

from datetime import date

from fastapi import HTTPException

from .. import repository
from ..models import Notice, NoticeView, User
from .notice_service import is_expired, to_notice_view


ADVANCED_OPERATORS = ("#", "&", "|", "!")


def _haystack(notice: Notice) -> str:
    return f"{notice.title} {notice.content} {' '.join(notice.tags)} {repository.source_name(notice.source_id)}".lower()


def _matches_token(notice: Notice, token: str) -> bool:
    term = token.strip()
    if not term:
        return True
    if term.startswith("#"):
        return term[1:] in notice.tags
    return term.lower() in _haystack(notice)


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


def _plain_terms(query: str) -> list[str]:
    return [term for term in query.split() if term]


def _is_advanced_query(query: str) -> bool:
    return any(operator in query for operator in ADVANCED_OPERATORS)


def _plain_query_score(notice: Notice, terms: list[str]) -> int:
    title = notice.title.lower()
    content = notice.content.lower()
    tags = " ".join(notice.tags).lower()
    source = repository.source_name(notice.source_id).lower()
    score = 0
    for term in terms:
        needle = term.lower()
        if needle in title:
            score += 8
        if needle in tags:
            score += 5
        if needle in source:
            score += 4
        if needle in content:
            score += 2
    return score


def _matches_posted_range(notice: Notice, posted_from: date | None, posted_to: date | None) -> bool:
    if posted_from and notice.posted_at < posted_from:
        return False
    if posted_to and notice.posted_at > posted_to:
        return False
    return True


def search(
    user: User,
    query: str,
    source_id: str | None = None,
    deadline: str | None = None,
    posted_from: date | None = None,
    posted_to: date | None = None,
) -> list[NoticeView]:
    normalized = " ".join(query.split())
    if not normalized:
        raise HTTPException(status_code=400, detail="검색어를 입력해주세요.")
    plain_terms = _plain_terms(normalized)
    advanced = _is_advanced_query(normalized)
    results = []
    for notice in repository.list_notices():
        if is_expired(notice) and not user.app_settings.show_expired:
            continue
        if source_id and notice.source_id != source_id:
            continue
        if deadline == "has_deadline" and notice.deadline is None:
            continue
        if not _matches_posted_range(notice, posted_from, posted_to):
            continue
        if advanced:
            if _matches_query(notice, normalized):
                results.append((0, to_notice_view(notice, user)))
            continue
        score = _plain_query_score(notice, plain_terms)
        if score and all(term.lower() in _haystack(notice) for term in plain_terms):
            results.append((score, to_notice_view(notice, user)))
    return [item for _, item in sorted(results, key=lambda row: (row[0], row[1].posted_at), reverse=True)]
