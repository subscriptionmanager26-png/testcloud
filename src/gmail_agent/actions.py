"""Executes the actions chosen by a reasoner against a Gmail client."""

from __future__ import annotations

import logging

from .gmail.base import GmailClient
from .models import ActionType, Email, Review

logger = logging.getLogger(__name__)


def execute_actions(
    client: GmailClient,
    email: Email,
    review: Review,
    dry_run: bool = False,
) -> list[str]:
    """Apply a review's actions. Returns a list of human-readable action descriptions.

    `notify` is handled by the notifier, not here, so it is recorded but not executed.
    """
    performed: list[str] = []
    for action in review.actions:
        desc = action.describe()
        if dry_run:
            performed.append(f"[dry-run] {desc}")
            continue

        if action.type is ActionType.LABEL and action.value:
            client.add_label(email.id, action.value)
        elif action.type is ActionType.ARCHIVE:
            client.archive(email.id)
        elif action.type is ActionType.MARK_READ:
            client.mark_read(email.id)
        elif action.type is ActionType.STAR:
            client.star(email.id)
        elif action.type is ActionType.DRAFT_REPLY and action.value:
            client.create_draft(email, action.value)
        elif action.type is ActionType.NOTIFY:
            pass  # handled by the notifier
        else:
            logger.debug("skipping unsupported/empty action %s", desc)
            continue
        performed.append(desc)
    return performed
