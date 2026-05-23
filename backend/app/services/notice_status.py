from __future__ import annotations

from datetime import date, timedelta

from ..models import Notice


def is_expired(notice: Notice) -> bool:
    return bool(notice.deadline and notice.deadline < date.today())


def is_deadline_soon(notice: Notice) -> bool:
    today = date.today()
    return bool(notice.deadline and today <= notice.deadline <= today + timedelta(days=3))


def matches_posted_range(notice: Notice, posted_from: date | None, posted_to: date | None) -> bool:
    if posted_from and notice.posted_at < posted_from:
        return False
    if posted_to and notice.posted_at > posted_to:
        return False
    return True
