"""A deterministic, dependency-free reasoner.

It uses simple heuristics to categorize email, choose a priority, and pick
actions. It always works (no API key required), which makes it the default
fallback and the backbone of the offline demo and tests.
"""

from __future__ import annotations

from ..models import Action, ActionType, Email, Priority, Review

_URGENT_TERMS = (
    "urgent",
    "asap",
    "immediately",
    "action required",
    "deadline",
    "past due",
    "final notice",
    "security alert",
    "suspicious",
    "verify your account",
)
_FINANCE_TERMS = ("invoice", "payment", "receipt", "billing", "statement", "refund")
_MEETING_TERMS = ("meeting", "calendar", "invite", "schedule", "zoom", "call")
_NEWSLETTER_TERMS = ("newsletter", "unsubscribe", "digest", "weekly update", "promotion", "sale")
_PERSONAL_HINTS = ("re:", "fwd:")


def _contains(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


class RuleBasedReasoner:
    def review(self, email: Email) -> Review:
        haystack = f"{email.subject}\n{email.snippet}\n{email.body}".lower()

        actions: list[Action] = []

        if _contains(haystack, _URGENT_TERMS):
            category = "urgent"
            priority = Priority.HIGH
            reasoning = "Contains urgency/security keywords, so it is surfaced immediately."
            actions = [
                Action(ActionType.LABEL, "Agent/Urgent"),
                Action(ActionType.STAR),
                Action(ActionType.NOTIFY),
            ]
        elif _contains(haystack, _FINANCE_TERMS):
            category = "finance"
            priority = Priority.MEDIUM
            reasoning = "Looks like a financial document worth tracking."
            actions = [
                Action(ActionType.LABEL, "Agent/Finance"),
                Action(ActionType.NOTIFY),
            ]
        elif _contains(haystack, _MEETING_TERMS):
            category = "meeting"
            priority = Priority.MEDIUM
            reasoning = "Mentions scheduling; flagged so you can respond."
            actions = [
                Action(ActionType.LABEL, "Agent/Meetings"),
                Action(ActionType.NOTIFY),
            ]
        elif _contains(haystack, _NEWSLETTER_TERMS):
            category = "newsletter"
            priority = Priority.LOW
            reasoning = "Bulk/marketing mail; archived and marked read to keep the inbox clean."
            actions = [
                Action(ActionType.LABEL, "Agent/Newsletters"),
                Action(ActionType.MARK_READ),
                Action(ActionType.ARCHIVE),
            ]
        elif _contains(email.subject.lower(), _PERSONAL_HINTS):
            category = "personal"
            priority = Priority.MEDIUM
            reasoning = "Part of an ongoing thread; drafting a quick acknowledgement."
            actions = [
                Action(ActionType.LABEL, "Agent/Personal"),
                Action(
                    ActionType.DRAFT_REPLY,
                    f"Hi,\n\nThanks for your message regarding \"{email.subject}\". "
                    "I'll take a look and get back to you shortly.\n\nBest regards",
                ),
                Action(ActionType.NOTIFY),
            ]
        else:
            category = "general"
            priority = Priority.LOW
            reasoning = "No strong signals; labelled for review."
            actions = [Action(ActionType.LABEL, "Agent/Review")]

        summary = email.snippet.strip() or email.subject.strip()
        if len(summary) > 140:
            summary = summary[:137] + "..."

        return Review(
            email_id=email.id,
            category=category,
            priority=priority,
            summary=summary,
            reasoning=reasoning,
            actions=actions,
        )
