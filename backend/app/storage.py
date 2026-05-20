from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Bookmark, Notification, Notice, User


def storage_dir() -> Path:
    configured = os.getenv("SKKU_SNS_STORAGE_DIR")
    if configured:
        path = Path(configured)
        if path.is_absolute():
            return path
        return Path(__file__).resolve().parents[2] / path
    return Path(__file__).resolve().parents[1] / "storage"


def storage_file(name: str) -> Path:
    return storage_dir() / name


def save_notices(notices: list[Notice]) -> None:
    _save_model_list("notices.json", notices)


def load_notices() -> list[Notice]:
    return _load_model_list("notices.json", Notice)


def save_user(user: User) -> None:
    path = storage_file("user.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(user.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8")


def load_user() -> User | None:
    path = storage_file("user.json")
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    return User.model_validate(payload)


def save_bookmarks(bookmarks: list[Bookmark]) -> None:
    _save_model_list("bookmarks.json", bookmarks)


def load_bookmarks() -> list[Bookmark]:
    return _load_model_list("bookmarks.json", Bookmark)


def save_notifications(notifications: list[Notification]) -> None:
    _save_model_list("notifications.json", notifications)


def load_notifications() -> list[Notification]:
    return _load_model_list("notifications.json", Notification)


def save_read_notices(read_notice_ids: set[str]) -> None:
    path = storage_file("read_notices.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(read_notice_ids), ensure_ascii=False, indent=2), encoding="utf-8")


def load_read_notices() -> set[str]:
    path = storage_file("read_notices.json")
    if not path.exists():
        return set()
    return set(json.loads(path.read_text(encoding="utf-8")))


def _save_model_list(name: str, items: list) -> None:
    path = storage_file(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [item.model_dump(mode="json") for item in items]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_model_list(name: str, model_class) -> list:
    path = storage_file(name)
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [model_class.model_validate(item) for item in payload]
