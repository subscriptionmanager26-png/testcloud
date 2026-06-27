"""Runtime configuration loaded from environment variables / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()

# Sensible defaults per provider so a single GMAIL_AGENT_LLM_PROVIDER value is enough.
_PROVIDER_DEFAULTS = {
    "openai": {"base_url": "https://api.openai.com/v1", "model": "gpt-4o-mini"},
    # Ollama runs a local model on your own machine: no API key, no cost, fully private.
    "ollama": {"base_url": "http://localhost:11434/v1", "model": "llama3.1"},
}


@dataclass
class LLMConfig:
    base_url: str
    model: str
    api_key: str | None = None


@dataclass
class Settings:
    # "mock" runs fully offline against fixtures; "real" talks to the Gmail API.
    mode: str = os.getenv("GMAIL_AGENT_MODE", "mock")

    # OAuth / Gmail API
    credentials_file: str = os.getenv("GMAIL_CREDENTIALS_FILE", "credentials.json")
    token_file: str = os.getenv("GMAIL_TOKEN_FILE", "token.json")

    # LLM reasoning. The agent reasons about each email with whatever model you point it at.
    #   provider: auto | openai | ollama | none
    #     - auto   : use an LLM if an API key is present, else fall back to rules
    #     - openai : any OpenAI-compatible hosted API (OpenAI, Groq, OpenRouter, ...)
    #     - ollama : a local model on your own machine (no API key, no cost)
    #     - none   : always use the deterministic rule-based reasoner
    llm_provider: str = os.getenv("GMAIL_AGENT_LLM_PROVIDER", "auto").lower()
    # Generic key (LLM_API_KEY) with OPENAI_API_KEY kept for backwards compatibility.
    llm_api_key: str | None = field(
        default_factory=lambda: os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or None
    )
    llm_base_url: str | None = field(
        default_factory=lambda: os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or None
    )
    llm_model: str | None = field(default_factory=lambda: os.getenv("GMAIL_AGENT_MODEL") or None)

    # Notifications (optional)
    slack_webhook_url: str | None = os.getenv("SLACK_WEBHOOK_URL") or None
    digest_file: str = os.getenv("GMAIL_AGENT_DIGEST_FILE", "digest.md")

    # Idempotency: where processed-email history is persisted across runs.
    state_file: str = os.getenv("GMAIL_AGENT_STATE_FILE", "state.json")

    # Mock mode: optional override for the fixture inbox (defaults to packaged samples).
    fixture_file: str | None = os.getenv("GMAIL_AGENT_FIXTURE_FILE") or None

    # Behaviour
    max_results: int = int(os.getenv("GMAIL_AGENT_MAX_RESULTS", "10"))
    poll_interval: int = int(os.getenv("GMAIL_AGENT_POLL_INTERVAL", "60"))

    def _effective_provider(self) -> str:
        if self.llm_provider == "auto":
            return "openai" if self.llm_api_key else "none"
        return self.llm_provider

    @property
    def use_llm(self) -> bool:
        return self._effective_provider() in _PROVIDER_DEFAULTS

    def llm_config(self) -> LLMConfig | None:
        """Resolve the concrete LLM settings, or None when reasoning should use rules."""
        provider = self._effective_provider()
        if provider not in _PROVIDER_DEFAULTS:
            return None
        defaults = _PROVIDER_DEFAULTS[provider]
        return LLMConfig(
            base_url=self.llm_base_url or defaults["base_url"],
            model=self.llm_model or defaults["model"],
            api_key=self.llm_api_key,
        )


def load_settings() -> Settings:
    return Settings()
