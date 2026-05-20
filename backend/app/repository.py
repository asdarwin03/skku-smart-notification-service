from __future__ import annotations

from datetime import datetime

from fastapi import HTTPException

from skku_sns_ai import are_similar_notices, classify_tags, summarize_notice

from .models import Bookmark, CrawledNotice, Notification, Notice, Source, User
from .seed_data import seed_bookmarks, seed_notifications, seed_notices, seed_sources, seed_user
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
    notices = {notice.id: notice for notice in (persisted_notices or seed_notices())}
    persisted_bookmarks = load_bookmarks() if load_storage else []
    persisted_notifications = load_notifications() if load_storage else []
    bookmarks = {bookmark.id: bookmark for bookmark in (persisted_bookmarks if load_storage else seed_bookmarks())}
    notifications = {notification.id: notification for notification in (persisted_notifications if load_storage else seed_notifications())}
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
        source_url=crawled.source_url,
        posted_at=crawled.posted_at,
        deadline=crawled.deadline,
        ai_summary=summarize_notice(crawled.title, crawled.content),
        tags=tags,
        dedup_hash=f"{crawled.source_id}:{crawled.source_url}",
        is_expired=bool(crawled.deadline and crawled.deadline < datetime.now().date()),
        created_at=datetime.now(),
    )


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
            result = are_similar_notices(incoming.model_dump(), existing.model_dump())
            if result.is_duplicate:
                duplicate = (existing, result)
                break
        if duplicate:
            duplicates += 1
            continue
        notices[incoming.id] = incoming
        added += 1
    if added or updated:
        save_notices(list(notices.values()))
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


initialize_state(load_storage=True)
