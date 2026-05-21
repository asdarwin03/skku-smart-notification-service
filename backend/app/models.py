from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotificationSettings(BaseModel):
    enabled: bool = True
    tag_filters: list[str] = Field(default_factory=list)
    dnd_start: str = "23:00"
    dnd_end: str = "07:00"


class AppSettings(BaseModel):
    language: str = "ko"
    theme: str = "system"
    show_expired: bool = False


class User(BaseModel):
    id: str
    student_id: str
    name: str
    department: str
    college: str
    subscribed_sources: list[str]
    subscribed_tags: list[str]
    notification_settings: NotificationSettings = Field(default_factory=NotificationSettings)
    app_settings: AppSettings = Field(default_factory=AppSettings)
    is_new_user: bool = True
    created_at: datetime


class Source(BaseModel):
    id: str
    name: str
    college: str
    crawl_url: str
    last_crawled_at: datetime | None = None


class Notice(BaseModel):
    id: str
    source_id: str
    title: str
    content: str
    content_html: str | None = None
    source_url: str
    posted_at: date
    deadline: date | None = None
    ai_summary: str | None = None
    tags: list[str]
    dedup_hash: str
    duplicate_of: str | None = None
    duplicate_score: float | None = None
    is_expired: bool = False
    created_at: datetime


class CrawledNotice(BaseModel):
    id: str
    source_id: str
    title: str
    content: str
    content_html: str | None = None
    source_url: str
    posted_at: date
    deadline: date | None = None


class Bookmark(BaseModel):
    id: str
    user_id: str
    notice_id: str
    deadline_alert: bool = False
    created_at: datetime


class Notification(BaseModel):
    id: str
    user_id: str
    notice_id: str
    type: Literal["new_notice", "deadline_reminder"]
    sent_at: datetime
    is_read: bool = False


class ProfileUpdate(BaseModel):
    source_ids: list[str]
    tags: list[str]
    notification_settings: NotificationSettings


class SubscriptionUpdate(BaseModel):
    source_ids: list[str]


class TagUpdate(BaseModel):
    tags: list[str]


class NotificationSettingsUpdate(BaseModel):
    enabled: bool
    tag_filters: list[str]
    dnd_start: str
    dnd_end: str


class AppSettingsUpdate(BaseModel):
    language: str | None = None
    theme: str | None = None
    show_expired: bool | None = None


class NoticeView(Notice):
    source_name: str
    is_bookmarked: bool
    is_read: bool
    is_deadline_soon: bool
    deadline_alert: bool


class NotificationView(Notification):
    notice_title: str
    notice_source_name: str
    notice_deadline: date | None = None


class ItemsResponse(BaseModel):
    items: list
