from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class AISettings:
    provider: str = "local"
    api_key: str = ""
    api_base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout_seconds: float = 20.0

    @property
    def uses_remote_llm(self) -> bool:
        return self.provider != "local" and bool(self.api_key.strip())


def load_ai_settings() -> AISettings:
    load_dotenv()
    return AISettings(
        provider=os.getenv("AI_PROVIDER", "local").strip().lower(),
        api_key=os.getenv("AI_API_KEY", "").strip(),
        api_base_url=os.getenv("AI_API_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        model=os.getenv("AI_MODEL", "gpt-4o-mini").strip(),
        timeout_seconds=float(os.getenv("AI_TIMEOUT_SECONDS", "20")),
    )
