from fastapi import HTTPException

from .. import repository
from ..models import AppSettingsUpdate, NotificationSettings, NotificationSettingsUpdate, ProfileUpdate, SubscriptionUpdate, TagUpdate, User


def _validate_sources(source_ids: list[str]) -> None:
    if not source_ids:
        raise HTTPException(status_code=400, detail="최소 1개 이상의 단과대학 또는 학과를 구독해야 합니다.")
    known = {source.id for source in repository.list_sources()}
    if any(source_id not in known for source_id in source_ids):
        raise HTTPException(status_code=400, detail="알 수 없는 구독 출처가 포함되어 있습니다.")


def update_profile(user: User, payload: ProfileUpdate) -> User:
    _validate_sources(payload.source_ids)
    user.subscribed_sources = payload.source_ids
    user.subscribed_tags = payload.tags
    user.notification_settings = payload.notification_settings
    user.is_new_user = False
    return repository.update_user(user)


def update_subscriptions(user: User, payload: SubscriptionUpdate) -> User:
    _validate_sources(payload.source_ids)
    user.subscribed_sources = payload.source_ids
    return repository.update_user(user)


def update_tags(user: User, payload: TagUpdate) -> User:
    user.subscribed_tags = payload.tags
    return repository.update_user(user)


def update_notification_settings(user: User, payload: NotificationSettingsUpdate) -> NotificationSettings:
    user.notification_settings = NotificationSettings(**payload.model_dump())
    repository.update_user(user)
    return user.notification_settings


def update_app_settings(user: User, payload: AppSettingsUpdate):
    data = payload.model_dump(exclude_none=True)
    for key, value in data.items():
        setattr(user.app_settings, key, value)
    repository.update_user(user)
    return user.app_settings
