from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from .models import Bookmark, Notification, Notice, Source, User
from .seed_data import seed_bookmarks, seed_notifications, seed_notices, seed_sources, seed_user

user: User
sources: dict[str, Source]
notices: dict[str, Notice]
bookmarks: dict[str, Bookmark]
notifications: dict[str, Notification]
read_notices: set[str]


def reset_state() -> None:
    global user, sources, notices, bookmarks, notifications, read_notices
    user = seed_user()
    sources = {source.id: source for source in seed_sources()}
    notices = {notice.id: notice for notice in seed_notices()}
    bookmarks = {bookmark.id: bookmark for bookmark in seed_bookmarks()}
    notifications = {notification.id: notification for notification in seed_notifications()}
    read_notices = set()


def get_user() -> User:
    return user


def update_user(next_user: User) -> User:
    global user
    user = next_user
    return user


def list_sources() -> list[Source]:
    return list(sources.values())


def source_name(source_id: str) -> str:
    return sources[source_id].name


def list_notices() -> list[Notice]:
    return list(notices.values())


def get_notice(notice_id: str) -> Notice:
    try:
        return notices[notice_id]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="공지사항을 찾을 수 없습니다.") from exc


def get_bookmark(user_id: str, notice_id: str) -> Bookmark | None:
    return next((bookmark for bookmark in bookmarks.values() if bookmark.user_id == user_id and bookmark.notice_id == notice_id), None)


def toggle_bookmark(user_id: str, notice_id: str) -> bool:
    get_notice(notice_id)
    bookmark = get_bookmark(user_id, notice_id)
    if bookmark:
        del bookmarks[bookmark.id]
        return False
    bookmark_id = f"bm-{notice_id}"
    bookmarks[bookmark_id] = Bookmark(id=bookmark_id, user_id=user_id, notice_id=notice_id, created_at=datetime.now())
    return True


def set_deadline_alert(user_id: str, notice_id: str) -> bool:
    notice = get_notice(notice_id)
    if notice.deadline is None:
        raise HTTPException(status_code=400, detail="마감일이 있는 공지만 알림을 설정할 수 있습니다.")
    bookmark = get_bookmark(user_id, notice_id)
    if bookmark is None:
        toggle_bookmark(user_id, notice_id)
        bookmark = get_bookmark(user_id, notice_id)
    assert bookmark is not None
    bookmark.deadline_alert = not bookmark.deadline_alert
    bookmarks[bookmark.id] = bookmark
    return bookmark.deadline_alert


def list_bookmarks(user_id: str) -> list[Bookmark]:
    return [bookmark for bookmark in bookmarks.values() if bookmark.user_id == user_id]


def mark_read(notice_id: str) -> None:
    get_notice(notice_id)
    read_notices.add(notice_id)


def is_read(notice_id: str) -> bool:
    return notice_id in read_notices


def list_notifications(user_id: str) -> list[Notification]:
    return [notification for notification in notifications.values() if notification.user_id == user_id]


def mark_notification_read(notification_id: str) -> Notification:
    try:
        notification = notifications[notification_id]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다.") from exc
    notification.is_read = True
    notifications[notification_id] = notification
    return notification


reset_state()
