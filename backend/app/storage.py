from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Notice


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
    path = storage_file("notices.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [notice.model_dump(mode="json") for notice in notices]
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_notices() -> list[Notice]:
    path = storage_file("notices.json")
    if not path.exists():
        return []
    payload = json.loads(path.read_text(encoding="utf-8"))
    return [Notice.model_validate(item) for item in payload]
