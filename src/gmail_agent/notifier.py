"""Notifies the user about noteworthy emails via console, a digest file, and Slack."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import httpx
from rich.console import Console
from rich.table import Table

from .models import Email, Priority, Review

logger = logging.getLogger(__name__)

_PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}
_PRIORITY_STYLE = {Priority.HIGH: "bold red", Priority.MEDIUM: "yellow", Priority.LOW: "dim"}


class Notifier:
    def __init__(
        self,
        digest_file: str | None = None,
        slack_webhook_url: str | None = None,
    ) -> None:
        self._digest_file = digest_file
        self._slack_webhook_url = slack_webhook_url
        self._console = Console()

    def notify(self, items: list[tuple[Email, Review]]) -> str:
        """Render and deliver a digest for the notify-worthy items. Returns the digest text."""
        notable = [
            (email, review)
            for email, review in items
            if review.notify
        ]
        notable.sort(key=lambda pair: _PRIORITY_ORDER[pair[1].priority])

        self._render_console(items, notable)
        digest = self._build_markdown(notable)
        if self._digest_file:
            with open(self._digest_file, "w", encoding="utf-8") as fh:
                fh.write(digest)
            logger.info("wrote digest to %s", self._digest_file)
        if self._slack_webhook_url and notable:
            self._post_slack(digest)
        return digest

    def _render_console(
        self,
        all_items: list[tuple[Email, Review]],
        notable: list[tuple[Email, Review]],
    ) -> None:
        table = Table(title="Gmail Agent — Inbox Review", show_lines=False)
        table.add_column("Priority")
        table.add_column("Category")
        table.add_column("From", overflow="fold", max_width=28)
        table.add_column("Subject", overflow="fold", max_width=40)
        table.add_column("Actions", overflow="fold", max_width=32)
        for email, review in all_items:
            actions = ", ".join(a.describe().split("(")[0] for a in review.actions)
            table.add_row(
                f"[{_PRIORITY_STYLE[review.priority]}]{review.priority.value}[/]",
                review.category,
                email.sender,
                email.subject,
                actions,
            )
        self._console.print(table)
        if notable:
            self._console.print(
                f"\n[bold]{len(notable)} email(s) need your attention.[/bold]"
            )
        else:
            self._console.print("\n[green]Nothing needs your attention right now.[/green]")

    def _build_markdown(self, notable: list[tuple[Email, Review]]) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        lines = [f"# Gmail Agent digest — {now}", ""]
        if not notable:
            lines.append("_No emails require your attention right now._")
            return "\n".join(lines) + "\n"
        lines.append(f"**{len(notable)} email(s) need your attention:**\n")
        for email, review in notable:
            lines.append(f"## [{review.priority.value.upper()}] {email.subject}")
            lines.append(f"- **From:** {email.sender}")
            lines.append(f"- **Category:** {review.category}")
            lines.append(f"- **Summary:** {review.summary}")
            lines.append(f"- **Why:** {review.reasoning}")
            actions = ", ".join(a.describe() for a in review.actions)
            lines.append(f"- **Actions taken:** {actions}")
            lines.append("")
        return "\n".join(lines) + "\n"

    def _post_slack(self, digest: str) -> None:
        try:
            resp = httpx.post(self._slack_webhook_url, json={"text": digest}, timeout=15)
            resp.raise_for_status()
            logger.info("posted digest to Slack")
        except Exception as exc:  # noqa: BLE001
            logger.warning("failed to post to Slack: %s", exc)
