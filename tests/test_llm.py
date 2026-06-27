"""Proves the runtime LLM reasoning path works against any OpenAI-compatible endpoint,
without OpenAI or any API key, by standing up a tiny local stub server.

This is exactly how a local model (e.g. Ollama at http://localhost:11434/v1) is consumed.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from gmail_agent.models import ActionType, Email, Priority
from gmail_agent.reasoning.llm import LLMReasoner

_CANNED_DECISION = {
    "category": "finance",
    "priority": "high",
    "summary": "Invoice INV-2048 has been paid.",
    "reasoning": "Financial document the user tracks closely.",
    "actions": [
        {"type": "label", "value": "Agent/Finance"},
        {"type": "star"},
        {"type": "notify"},
    ],
}


class _StubHandler(BaseHTTPRequestHandler):
    received_auth = None

    def do_POST(self):  # noqa: N802 - required name
        type(self).received_auth = self.headers.get("Authorization")
        length = int(self.headers.get("Content-Length", "0"))
        self.rfile.read(length)
        body = json.dumps(
            {"choices": [{"message": {"content": json.dumps(_CANNED_DECISION)}}]}
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # silence test server logs
        pass


@pytest.fixture()
def stub_server():
    server = HTTPServer(("127.0.0.1", 0), _StubHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        yield f"http://{host}:{port}/v1", _StubHandler
    finally:
        server.shutdown()
        thread.join()


def _email() -> Email:
    return Email(
        id="msg-002",
        thread_id="t",
        sender="Stripe <invoices@stripe.com>",
        subject="Your invoice #INV-2048 is available",
        snippet="Your invoice and receipt are available.",
        body="Invoice #INV-2048 for $42.00 has been paid.",
    )


def test_llm_reasoner_calls_model_and_parses_decision(stub_server):
    base_url, handler = stub_server
    # No API key, just like a local model.
    reasoner = LLMReasoner(api_key=None, base_url=base_url, model="llama3.1")
    review = reasoner.review(_email())

    assert review.category == "finance"
    assert review.priority is Priority.HIGH
    assert review.notify is True
    assert any(a.type is ActionType.STAR for a in review.actions)
    # Confirm we really hit the model endpoint with no auth header.
    assert handler.received_auth is None


def test_llm_reasoner_falls_back_on_unreachable_endpoint():
    # Nothing listening here -> must degrade to rule-based reasoning, never crash.
    reasoner = LLMReasoner(api_key=None, base_url="http://127.0.0.1:9/v1", model="x")
    review = reasoner.review(_email())
    assert review.category == "finance"  # rule-based reasoner result
