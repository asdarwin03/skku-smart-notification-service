from __future__ import annotations

from .. import repository
from ..models import Notice, NoticeView, User
from .dedupe_view import dedupe_notice_views
from .notice_status import is_deadline_soon, is_expired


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


def sort_and_dedupe_notice_views(notices: list[NoticeView], user: User) -> list[NoticeView]:
    sorted_notices = sorted(notices, key=lambda item: item.posted_at, reverse=True)
    return dedupe_notice_view_results(sorted_notices, user)


def dedupe_notice_view_results(notices: list[NoticeView], user: User) -> list[NoticeView]:
    return dedupe_notice_views(notices, user)
