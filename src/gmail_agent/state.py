"""Persistent record of which emails the agent has already handled.

This is what makes the continuous loop idempotent: every email is processed
exactly once, even though the agent polls the inbox repeatedly. Without it, a
long-running agent would re-notify/re-star/re-label the same email every cycle.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Cap the on-disk history so the file cannot grow without bound.
_MAX_REMEMBERED = 5000


class StateStore:
    def __init__(self, path: str | Path | None = "state.json") -> None:
        # path=None keeps state in memory only (handy for tests / dry runs).
        self._path = Path(path) if path else None
        self._order: list[str] = []
        self._seen: set[str] = set()
        self._load()

    def _load(self) -> None:
        if not self._path or not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            self._order = list(data.get("processed", []))
            self._seen = set(self._order)
            logger.info("loaded %d processed id(s) from %s", len(self._seen), self._path)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("could not read state file %s (%s); starting fresh", self._path, exc)

    def is_processed(self, email_id: str) -> bool:
        return email_id in self._seen

    def mark_processed(self, email_id: str) -> None:
        if email_id in self._seen:
            return
        self._seen.add(email_id)
        self._order.append(email_id)
        if len(self._order) > _MAX_REMEMBERED:
            evicted = self._order[:-_MAX_REMEMBERED]
            self._order = self._order[-_MAX_REMEMBERED:]
            self._seen = set(self._order)
            logger.debug("evicted %d old id(s) from state", len(evicted))

    def save(self) -> None:
        if not self._path:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps({"processed": self._order}), encoding="utf-8")
        tmp.replace(self._path)  # atomic on POSIX
