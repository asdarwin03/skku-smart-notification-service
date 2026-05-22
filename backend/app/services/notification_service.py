from fastapi import HTTPException

from .. import repository
from ..models import Notification, NotificationView, User


def list_user_notifications(user: User) -> list[NotificationView]:
    repository.sync_deadline_reminders(user.id)
    views = []
    for notification in repository.list_notifications(user.id):
        try:
            views.append(repository.to_notification_view(notification))
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
            repository.delete_notification(notification.id, user.id)
    return sorted(views, key=lambda item: item.sent_at, reverse=True)


def mark_read(notification_id: str) -> Notification:
    return repository.mark_notification_read(notification_id)


def delete_notification(notification_id: str, user: User) -> dict:
    repository.delete_notification(notification_id, user.id)
    return {"id": notification_id, "deleted": True}


def delete_notifications(scope: str, user: User) -> dict:
    if scope not in {"read", "all"}:
        return {"deleted": 0, "scope": scope}
    deleted = repository.delete_notifications(user.id, read_only=scope == "read")
    return {"deleted": deleted, "scope": scope}
