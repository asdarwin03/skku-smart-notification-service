from __future__ import annotations

from datetime import date, timedelta

from .. import repository
from ..models import Notice, NoticeView, User


def is_expired(notice: Notice) -> bool:
    return bool(notice.deadline and notice.deadline < date.today())


def is_deadline_soon(notice: Notice) -> bool:
    today = date.today()
    return bool(notice.deadline and today <= notice.deadline <= today + timedelta(days=3))


def to_notice_view(notice: Notice, user: User) -> NoticeView:
    bookmark = repository.get_bookmark(user.id, notice.id)
    data = notice.model_dump()
    data["is_expired"] = is_expired(notice)
    return NoticeView(
        **data,
        source_name=repository.source_name(notice.source_id),
        is_bookmarked=bookmark is not None,
        is_read=repository.is_read(notice.id),
        is_deadline_soon=is_deadline_soon(notice),
        deadline_alert=bool(bookmark and bookmark.deadline_alert),
    )


def _matches_source_interest(notice: Notice, user: User) -> bool:
    return notice.source_id in user.subscribed_sources


def _matches_tag_interest(notice: Notice, user: User) -> bool:
    return bool(set(notice.tags) & set(user.subscribed_tags))


def _matches_posted_range(notice: Notice, posted_from: date | None, posted_to: date | None) -> bool:
    if posted_from and notice.posted_at < posted_from:
        return False
    if posted_to and notice.posted_at > posted_to:
        return False
    return True


def _matches_feed_filter(notice: Notice, user: User, filter_name: str) -> bool:
    if filter_name == "all":
        return True
    if filter_name == "interest":
        return _matches_source_interest(notice, user) or _matches_tag_interest(notice, user)
    if filter_name == "source-tag-interest":
        return _matches_source_interest(notice, user) and _matches_tag_interest(notice, user)
    if filter_name == "source-interest":
        return _matches_source_interest(notice, user)
    if filter_name == "tag-interest":
        return _matches_tag_interest(notice, user)
    return True


def list_feed(user: User, filter_name: str = "interest", posted_from: date | None = None, posted_to: date | None = None) -> list[NoticeView]:
    results = []
    for notice in repository.list_notices():
        if not _matches_feed_filter(notice, user, filter_name):
            continue
        if not _matches_posted_range(notice, posted_from, posted_to):
            continue
        if is_expired(notice) and not user.app_settings.show_expired:
            continue
        if filter_name == "deadline" and not is_deadline_soon(notice):
            continue
        if filter_name == "unread" and repository.is_read(notice.id):
            continue
        results.append(to_notice_view(notice, user))
    return sorted(results, key=lambda item: item.posted_at, reverse=True)


def get_detail(notice_id: str, user: User) -> NoticeView:
    repository.mark_read(notice_id)
    return to_notice_view(repository.get_notice(notice_id), user)


def toggle_bookmark(notice_id: str, user: User) -> dict:
    is_bookmarked = repository.toggle_bookmark(user.id, notice_id)
    return {"notice_id": notice_id, "is_bookmarked": is_bookmarked}


def toggle_deadline_alert(notice_id: str, user: User) -> dict:
    enabled = repository.set_deadline_alert(user.id, notice_id)
    return {"notice_id": notice_id, "deadline_alert": enabled}


def list_saved(user: User, posted_from: date | None = None, posted_to: date | None = None) -> list[NoticeView]:
    results = []
    for bookmark in repository.list_bookmarks(user.id):
        notice = repository.get_notice(bookmark.notice_id)
        if not _matches_posted_range(notice, posted_from, posted_to):
            continue
        results.append(to_notice_view(notice, user))
    return sorted(results, key=lambda item: item.posted_at, reverse=True)
