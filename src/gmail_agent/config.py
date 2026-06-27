"""Runtime configuration loaded from environment variables / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    # "mock" runs fully offline against fixtures; "real" talks to the Gmail API.
    mode: str = os.getenv("GMAIL_AGENT_MODE", "mock")

    # OAuth / Gmail API
    credentials_file: str = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
    token_file: str = os.getenv("GMAIL_TOKEN_FILE", "token.json")

    # LLM reasoning (optional). When unset, the agent uses the rule-based reasoner.
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY") or None
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    openai_model: str = os.getenv("GMAIL_AGENT_MODEL", "gpt-4o-mini")

    # Notifications (optional)
    slack_webhook_url: str | None = os.getenv("SLACK_WEBHOOK_URL") or None
    digest_file: str = os.getenv("GMAIL_AGENT_DIGEST_FILE", "digest.md")

    # Behaviour
    max_results: int = int(os.getenv("GMAIL_AGENT_MAX_RESULTS", "10"))
    poll_interval: int = int(os.getenv("GMAIL_AGENT_POLL_INTERVAL", "60"))

    @property
    def use_llm(self) -> bool:
        return bool(self.openai_api_key)


def load_settings() -> Settings:
    return Settings()
