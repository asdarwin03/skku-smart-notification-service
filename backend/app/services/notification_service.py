from .. import repository
from ..models import Notification, User


def list_user_notifications(user: User) -> list[Notification]:
    return sorted(repository.list_notifications(user.id), key=lambda item: item.sent_at, reverse=True)


def mark_read(notification_id: str) -> Notification:
    return repository.mark_notification_read(notification_id)
