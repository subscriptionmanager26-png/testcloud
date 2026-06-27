"""An in-memory Gmail client backed by JSON fixtures.

This lets the whole agent pipeline run end-to-end with no Google credentials,
which is ideal for local development, tests, and demos.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from ..models import Email

logger = logging.getLogger(__name__)

_DEFAULT_FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sample_emails.json"


class MockGmailClient:
    def __init__(self, fixture_path: str | Path | None = None) -> None:
        path = Path(fixture_path) if fixture_path else _DEFAULT_FIXTURE
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
        self._emails: dict[str, Email] = {}
        for item in raw:
            email = Email(
                id=item["id"],
                thread_id=item.get("thread_id", item["id"]),
                sender=item["sender"],
                subject=item["subject"],
                snippet=item.get("snippet", ""),
                body=item.get("body", item.get("snippet", "")),
                to=item.get("to", "me@example.com"),
                date=item.get("date", ""),
                labels=list(item.get("labels", ["INBOX", "UNREAD"])),
            )
            self._emails[email.id] = email
        # Record of everything the agent did, useful for assertions and demos.
        self.applied: list[tuple[str, str, str | None]] = []

    def fetch_unread(self, max_results: int = 10) -> list[Email]:
        unread = [e for e in self._emails.values() if "UNREAD" in e.labels]
        return unread[:max_results]

    def add_label(self, email_id: str, label_name: str) -> None:
        self._emails[email_id].labels.append(label_name)
        self.applied.append((email_id, "label", label_name))
        logger.info("[mock] labelled %s as %s", email_id, label_name)

    def archive(self, email_id: str) -> None:
        labels = self._emails[email_id].labels
        if "INBOX" in labels:
            labels.remove("INBOX")
        self.applied.append((email_id, "archive", None))
        logger.info("[mock] archived %s", email_id)

    def mark_read(self, email_id: str) -> None:
        labels = self._emails[email_id].labels
        if "UNREAD" in labels:
            labels.remove("UNREAD")
        self.applied.append((email_id, "mark_read", None))
        logger.info("[mock] marked %s read", email_id)

    def star(self, email_id: str) -> None:
        self._emails[email_id].labels.append("STARRED")
        self.applied.append((email_id, "star", None))
        logger.info("[mock] starred %s", email_id)

    def create_draft(self, email: Email, body: str) -> None:
        self.applied.append((email.id, "draft_reply", body))
        logger.info("[mock] drafted reply to %s", email.id)
