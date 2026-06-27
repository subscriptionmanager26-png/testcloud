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

logger = logging.getLogger(__name__)


def build_gmail_client(settings: Settings) -> GmailClient:
    if settings.mode == "real":
        from .gmail.real import RealGmailClient

        logger.info("using real Gmail client")
        return RealGmailClient(settings.credentials_file, settings.token_file)
    logger.info("using mock Gmail client (offline fixtures)")
    return MockGmailClient()


def build_reasoner(settings: Settings) -> Reasoner:
    if settings.use_llm:
        from .reasoning.llm import LLMReasoner

        logger.info("using LLM reasoner (model=%s)", settings.openai_model)
        return LLMReasoner(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model=settings.openai_model,
        )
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
    )
