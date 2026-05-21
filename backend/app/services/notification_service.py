from .. import repository
from ..models import Notification, NotificationView, User


def list_user_notifications(user: User) -> list[NotificationView]:
    repository.sync_deadline_reminders(user.id)
    views = [repository.to_notification_view(notification) for notification in repository.list_notifications(user.id)]
    return sorted(views, key=lambda item: item.sent_at, reverse=True)


def mark_read(notification_id: str) -> Notification:
    return repository.mark_notification_read(notification_id)


def delete_notification(notification_id: str, user: User) -> dict:
    repository.delete_notification(notification_id, user.id)
    return {"id": notification_id, "deleted": True}
