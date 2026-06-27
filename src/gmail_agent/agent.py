"""The orchestrator that ties Gmail, reasoning, actions, and notifications together."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

from .actions import execute_actions
from .gmail.base import GmailClient
from .models import Email, Review
from .notifier import Notifier
from .reasoning.base import Reasoner

logger = logging.getLogger(__name__)


@dataclass
class RunResult:
    reviewed: int = 0
    notified: int = 0
    actions_performed: list[str] = field(default_factory=list)
    digest: str = ""
    items: list[tuple[Email, Review]] = field(default_factory=list)


class Agent:
    def __init__(
        self,
        gmail: GmailClient,
        reasoner: Reasoner,
        notifier: Notifier,
        dry_run: bool = False,
    ) -> None:
        self._gmail = gmail
        self._reasoner = reasoner
        self._notifier = notifier
        self._dry_run = dry_run

    def run_once(self, max_results: int = 10) -> RunResult:
        emails = self._gmail.fetch_unread(max_results=max_results)
        logger.info("fetched %d unread email(s)", len(emails))

        result = RunResult()
        for email in emails:
            review = self._reasoner.review(email)
            performed = execute_actions(self._gmail, email, review, dry_run=self._dry_run)
            result.actions_performed.extend(f"{email.id}: {p}" for p in performed)
            result.items.append((email, review))
        result.reviewed = len(emails)

        result.digest = self._notifier.notify(result.items)
        result.notified = sum(1 for _, r in result.items if r.notify)
        return result

    def run_forever(self, max_results: int = 10, interval: int = 60) -> None:
        logger.info("starting agent loop (interval=%ss)", interval)
        while True:
            try:
                self.run_once(max_results=max_results)
            except Exception:  # noqa: BLE001 - keep the loop alive
                logger.exception("run failed; will retry next interval")
            time.sleep(interval)
