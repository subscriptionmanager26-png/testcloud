"""Protocol describing the Gmail operations the agent depends on."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..models import Email


@runtime_checkable
class GmailClient(Protocol):
    """A minimal Gmail surface used by the agent.

    Implementations may talk to the real Gmail API or operate on fixtures.
    """

    def fetch_unread(self, max_results: int = 10) -> list[Email]:
        ...

    def add_label(self, email_id: str, label_name: str) -> None:
        ...

    def archive(self, email_id: str) -> None:
        ...

    def mark_read(self, email_id: str) -> None:
        ...

    def star(self, email_id: str) -> None:
        ...

    def create_draft(self, email: Email, body: str) -> None:
        ...
