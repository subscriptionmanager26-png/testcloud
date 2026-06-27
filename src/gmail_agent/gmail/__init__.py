"""Gmail client implementations (mock + real Gmail API)."""

from .base import GmailClient
from .mock import MockGmailClient

__all__ = ["GmailClient", "MockGmailClient"]
