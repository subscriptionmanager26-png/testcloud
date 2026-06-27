"""Reasoner protocol."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..models import Email, Review


@runtime_checkable
class Reasoner(Protocol):
    def review(self, email: Email) -> Review:
        """Assess an email and decide which actions to take."""
        ...
