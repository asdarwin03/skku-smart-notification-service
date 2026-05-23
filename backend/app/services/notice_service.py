from __future__ import annotations

from datetime import date

from .. import repository
from ..models import NoticeView, User
from .feed_filters import matches_feed_filter
from .notice_status import is_deadline_soon, is_expired, matches_posted_range
from .notice_views import sort_and_dedupe_notice_views, to_notice_view


def list_feed(
    user: User,
    filter_name: str = "interest",
    posted_from: date | None = None,
    posted_to: date | None = None,
) -> list[NoticeView]:
    results = []
    for notice in repository.list_notices():
        if not matches_feed_filter(notice, user, filter_name):
            continue
        if not matches_posted_range(notice, posted_from, posted_to):
            continue
        if is_expired(notice) and not user.app_settings.show_expired:
            continue
        if filter_name == "deadline" and not is_deadline_soon(notice):
            continue
        if filter_name == "unread" and repository.is_read(notice.id):
            continue
        results.append(to_notice_view(notice, user))
    return sort_and_dedupe_notice_views(results, user)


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
        if not matches_posted_range(notice, posted_from, posted_to):
            continue
        results.append(to_notice_view(notice, user))
    return sort_and_dedupe_notice_views(results, user)
