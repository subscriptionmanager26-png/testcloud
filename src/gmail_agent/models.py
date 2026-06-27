"""Core data models shared across the agent."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Priority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ActionType(str, Enum):
    LABEL = "label"
    ARCHIVE = "archive"
    MARK_READ = "mark_read"
    STAR = "star"
    DRAFT_REPLY = "draft_reply"
    NOTIFY = "notify"


@dataclass
class Email:
    """A normalized representation of a Gmail message."""

    id: str
    thread_id: str
    sender: str
    subject: str
    snippet: str
    body: str = ""
    to: str = ""
    date: str = ""
    labels: list[str] = field(default_factory=list)


@dataclass
class Action:
    """A single action the agent decided to take on an email."""

    type: ActionType
    value: str | None = None

    def describe(self) -> str:
        if self.value:
            return f"{self.type.value}({self.value})"
        return self.type.value


@dataclass
class Review:
    """The agent's assessment of a single email."""

    email_id: str
    category: str
    priority: Priority
    summary: str
    reasoning: str
    actions: list[Action] = field(default_factory=list)

    @property
    def notify(self) -> bool:
        return any(a.type is ActionType.NOTIFY for a in self.actions)
