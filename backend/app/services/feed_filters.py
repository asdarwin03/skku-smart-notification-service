from __future__ import annotations

from ..models import Notice, User


def matches_source_interest(notice: Notice, user: User) -> bool:
    return notice.source_id in user.subscribed_sources


def matches_tag_interest(notice: Notice, user: User) -> bool:
    return bool(set(notice.tags) & set(user.subscribed_tags))


def matches_feed_filter(notice: Notice, user: User, filter_name: str) -> bool:
    if filter_name == "all":
        return True
    if filter_name == "interest":
        return matches_source_interest(notice, user) or matches_tag_interest(notice, user)
    if filter_name == "source-tag-interest":
        return matches_source_interest(notice, user) and matches_tag_interest(notice, user)
    if filter_name == "source-interest":
        return matches_source_interest(notice, user)
    if filter_name == "tag-interest":
        return matches_tag_interest(notice, user)
    return True
