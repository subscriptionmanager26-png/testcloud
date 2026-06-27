"""Builds agent components from settings, wiring mock/real and rules/LLM variants."""

from __future__ import annotations

import logging

from .agent import Agent
from .config import Settings
from .gmail.base import GmailClient
from .gmail.mock import MockGmailClient
from .notifier import Notifier
from .reasoning.base import Reasoner
from .reasoning.rules import RuleBasedReasoner
from .state import StateStore

logger = logging.getLogger(__name__)


def build_gmail_client(settings: Settings) -> GmailClient:
    if settings.mode == "real":
        from .gmail.real import RealGmailClient

        logger.info("using real Gmail client")
        return RealGmailClient(settings.credentials_file, settings.token_file)
    logger.info("using mock Gmail client (offline fixtures)")
    return MockGmailClient(settings.fixture_file)


def build_reasoner(settings: Settings) -> Reasoner:
    llm = settings.llm_config()
    if llm is not None:
        from .reasoning.llm import LLMReasoner

        logger.info("using LLM reasoner (model=%s at %s)", llm.model, llm.base_url)
        return LLMReasoner(api_key=llm.api_key, base_url=llm.base_url, model=llm.model)
    logger.info("using rule-based reasoner")
    return RuleBasedReasoner()


def build_notifier(settings: Settings) -> Notifier:
    return Notifier(
        digest_file=settings.digest_file,
        slack_webhook_url=settings.slack_webhook_url,
    )


def build_agent(settings: Settings, dry_run: bool = False) -> Agent:
    return Agent(
        gmail=build_gmail_client(settings),
        reasoner=build_reasoner(settings),
        notifier=build_notifier(settings),
        dry_run=dry_run,
        state=StateStore(settings.state_file),
    )
