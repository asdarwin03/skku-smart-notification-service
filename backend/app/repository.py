from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import HTTPException

from skku_sns_ai import are_similar_notices, classify_tags, summarize_notice

from .models import Bookmark, CrawledNotice, Notification, NotificationView, Notice, Source, User
from .seed_data import seed_sources, seed_user
from .storage import (
    load_bookmarks,
    load_notifications,
    load_notices,
    load_read_notices,
    load_user,
    save_bookmarks,
    save_notifications,
    save_notices,
    save_read_notices,
    save_user,
)

user: User
sources: dict[str, Source]
notices: dict[str, Notice]
bookmarks: dict[str, Bookmark]
notifications: dict[str, Notification]
read_notices: set[str]


def initialize_state(load_storage: bool = True) -> None:
    global user, sources, notices, bookmarks, notifications, read_notices
    user = load_user() if load_storage else None
    if user is None:
        user = seed_user()
    sources = {source.id: source for source in seed_sources()}
    persisted_notices = load_notices() if load_storage else []
    notices = {notice.id: notice for notice in persisted_notices}
    persisted_bookmarks = load_bookmarks() if load_storage else []
    persisted_notifications = load_notifications() if load_storage else []
    bookmarks = {bookmark.id: bookmark for bookmark in persisted_bookmarks}
    notifications = {notification.id: notification for notification in persisted_notifications}
    read_notices = load_read_notices() if load_storage else set()


def reset_state() -> None:
    initialize_state(load_storage=False)


def get_user() -> User:
    return user


def update_user(next_user: User) -> User:
    global user
    user = next_user
    save_user(user)
    return user


def list_sources() -> list[Source]:
    return list(sources.values())


def source_name(source_id: str) -> str:
    return sources[source_id].name


def list_notices() -> list[Notice]:
    return list(notices.values())


def clear_notice_cache() -> int:
    global notices, bookmarks, notifications, read_notices
    cleared = len(notices)
    notices = {}
    bookmarks = {}
    notifications = {}
    read_notices = set()
    save_notices([])
    save_bookmarks([])
    save_notifications([])
    save_read_notices(set())
    return cleared


def _notice_from_crawled(crawled: CrawledNotice) -> Notice:
    tags = classify_tags(crawled.title, crawled.content, ["장학금", "취업·인턴", "교환학생", "연구·학술", "AI", "세미나", "행사·공모전", "학사·수강"])
    return Notice(
        id=crawled.id,
        source_id=crawled.source_id,
        title=crawled.title,
        content=crawled.content,
        content_html=crawled.content_html,
        source_url=crawled.source_url,
        posted_at=crawled.posted_at,
        deadline=crawled.deadline,
        ai_summary=summarize_notice(crawled.title, crawled.content),
        tags=tags,
        dedup_hash=f"{crawled.source_id}:{crawled.source_url}",
        is_expired=bool(crawled.deadline and crawled.deadline < datetime.now().date()),
        created_at=datetime.now(),
    )


def _notification_tags_for(next_user: User) -> list[str]:
    return next_user.notification_settings.tag_filters or next_user.subscribed_tags


def _matches_notification_interest(notice: Notice, next_user: User) -> bool:
    tags = _notification_tags_for(next_user)
    return not tags or bool(set(notice.tags) & set(tags))


def _ensure_notification(notice: Notice, notification_type: str, next_user: User | None = None) -> bool:
    target_user = next_user or user
    if not target_user.notification_settings.enabled:
        return False
    if notification_type == "new_notice" and not _matches_notification_interest(notice, target_user):
        return False
    notification_id = f"notif-{notification_type}-{notice.id}"
    if notification_id in notifications:
        return False
    notifications[notification_id] = Notification(
        id=notification_id,
        user_id=target_user.id,
        notice_id=notice.id,
        type=notification_type,
        sent_at=datetime.now(),
    )
    return True


def upsert_crawled_notices(crawled_items: list[CrawledNotice]) -> dict:
    added = 0
    updated = 0
    duplicates = 0
    for crawled in crawled_items:
        incoming = _notice_from_crawled(crawled)
        exact = next((notice for notice in notices.values() if notice.dedup_hash == incoming.dedup_hash or notice.source_url == incoming.source_url), None)
        if exact:
            incoming.created_at = exact.created_at
            notices[exact.id] = incoming.model_copy(update={"id": exact.id})
            updated += 1
            continue
        duplicate = None
        for existing in notices.values():
            if existing.source_id != incoming.source_id:
                continue
            result = are_similar_notices(incoming.model_dump(), existing.model_dump())
            if result.is_duplicate:
                duplicate = (existing, result)
                break
        if duplicate:
            duplicates += 1
            continue
        notices[incoming.id] = incoming
        _ensure_notification(incoming, "new_notice")
        added += 1
    if added or updated:
        save_notices(list(notices.values()))
        save_notifications(list(notifications.values()))
    return {"added": added, "updated": updated, "duplicates": duplicates}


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
        save_bookmarks(list(bookmarks.values()))
        return False
    bookmark_id = f"bm-{notice_id}"
    bookmarks[bookmark_id] = Bookmark(id=bookmark_id, user_id=user_id, notice_id=notice_id, created_at=datetime.now())
    save_bookmarks(list(bookmarks.values()))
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
    if bookmark.deadline_alert:
        _ensure_deadline_reminder(notice, user_id)
    save_bookmarks(list(bookmarks.values()))
    return bookmark.deadline_alert


def list_bookmarks(user_id: str) -> list[Bookmark]:
    return [bookmark for bookmark in bookmarks.values() if bookmark.user_id == user_id]


def mark_read(notice_id: str) -> None:
    get_notice(notice_id)
    read_notices.add(notice_id)
    save_read_notices(read_notices)


def is_read(notice_id: str) -> bool:
    return notice_id in read_notices


def list_notifications(user_id: str) -> list[Notification]:
    return [notification for notification in notifications.values() if notification.user_id == user_id]


def to_notification_view(notification: Notification) -> NotificationView:
    notice = get_notice(notification.notice_id)
    return NotificationView(
        **notification.model_dump(),
        notice_title=notice.title,
        notice_source_name=source_name(notice.source_id),
        notice_deadline=notice.deadline,
    )


def _ensure_deadline_reminder(notice: Notice, user_id: str) -> bool:
    if notice.deadline is None or notice.is_expired:
        return False
    today = datetime.now().date()
    if not today <= notice.deadline <= today + timedelta(days=3):
        return False
    created = _ensure_notification(notice, "deadline_reminder")
    if created:
        save_notifications(list(notifications.values()))
    return created


def sync_deadline_reminders(user_id: str) -> None:
    changed = False
    for bookmark in list_bookmarks(user_id):
        if not bookmark.deadline_alert:
            continue
        changed = _ensure_deadline_reminder(get_notice(bookmark.notice_id), user_id) or changed
    if changed:
        save_notifications(list(notifications.values()))


def state_counts() -> dict[str, int]:
    return {
        "sources": len(sources),
        "notices": len(notices),
        "bookmarks": len(bookmarks),
        "notifications": len(notifications),
        "read_notices": len(read_notices),
    }


def mark_notification_read(notification_id: str) -> Notification:
    try:
        notification = notifications[notification_id]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다.") from exc
    notification.is_read = True
    notifications[notification_id] = notification
    save_notifications(list(notifications.values()))
    return notification


def delete_notification(notification_id: str, user_id: str) -> None:
    try:
        notification = notifications[notification_id]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다.") from exc
    if notification.user_id != user_id:
        raise HTTPException(status_code=404, detail="알림을 찾을 수 없습니다.")
    del notifications[notification_id]
    save_notifications(list(notifications.values()))


def delete_notifications(user_id: str, read_only: bool = False) -> int:
    target_ids = [
        notification.id
        for notification in notifications.values()
        if notification.user_id == user_id and (not read_only or notification.is_read)
    ]
    for notification_id in target_ids:
        del notifications[notification_id]
    if target_ids:
        save_notifications(list(notifications.values()))
    return len(target_ids)


initialize_state(load_storage=True)
