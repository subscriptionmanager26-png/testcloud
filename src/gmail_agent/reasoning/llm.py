"""An LLM-backed reasoner using an OpenAI-compatible chat completions API.

If anything goes wrong (no key, network error, malformed output) it transparently
falls back to the deterministic rule-based reasoner so the agent never stalls.
"""

from __future__ import annotations

import json
import logging

import httpx

from ..models import Action, ActionType, Email, Priority, Review
from .rules import RuleBasedReasoner

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are an autonomous email assistant. For each email, decide how to \
handle it on the user's behalf. Respond with STRICT JSON (no markdown) of the form:
{
  "category": "<short category, e.g. urgent|finance|meeting|newsletter|personal|general>",
  "priority": "high|medium|low",
  "summary": "<one sentence summary>",
  "reasoning": "<why you chose these actions>",
  "actions": [
    {"type": "label", "value": "Agent/SomeLabel"},
    {"type": "archive"},
    {"type": "mark_read"},
    {"type": "star"},
    {"type": "draft_reply", "value": "<reply text>"},
    {"type": "notify"}
  ]
}
Include "notify" whenever the user should be told about the email. Only include actions
that are appropriate. Always include at least one "label" action."""


class LLMReasoner:
    def __init__(self, api_key: str | None, base_url: str, model: str) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._fallback = RuleBasedReasoner()

    def review(self, email: Email) -> Review:
        try:
            return self._review_via_llm(email)
        except Exception as exc:  # noqa: BLE001 - any failure should degrade gracefully
            logger.warning("LLM reasoning failed (%s); using rule-based fallback", exc)
            return self._fallback.review(email)

    def _review_via_llm(self, email: Email) -> Review:
        user_content = (
            f"From: {email.sender}\nSubject: {email.subject}\n\n"
            f"{email.body or email.snippet}"
        )
        # Local models (e.g. Ollama) accept requests with no Authorization header.
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        resp = httpx.post(
            f"{self._base_url}/chat/completions",
            headers=headers,
            json={
                "model": self._model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
            },
            timeout=30,
        )
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
        return self._parse(email, data)

    def _parse(self, email: Email, data: dict) -> Review:
        actions: list[Action] = []
        for raw in data.get("actions", []):
            try:
                actions.append(Action(ActionType(raw["type"]), raw.get("value")))
            except (KeyError, ValueError):
                continue
        if not actions:
            actions = [Action(ActionType.LABEL, "Agent/Review")]
        try:
            priority = Priority(data.get("priority", "low"))
        except ValueError:
            priority = Priority.LOW
        return Review(
            email_id=email.id,
            category=data.get("category", "general"),
            priority=priority,
            summary=data.get("summary", email.subject),
            reasoning=data.get("reasoning", "LLM assessment."),
            actions=actions,
        )
