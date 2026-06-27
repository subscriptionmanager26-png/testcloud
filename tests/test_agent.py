from gmail_agent.agent import Agent
from gmail_agent.gmail.mock import MockGmailClient
from gmail_agent.notifier import Notifier
from gmail_agent.reasoning.rules import RuleBasedReasoner


def _build(tmp_path, dry_run=False):
    client = MockGmailClient()
    notifier = Notifier(digest_file=str(tmp_path / "digest.md"))
    agent = Agent(client, RuleBasedReasoner(), notifier, dry_run=dry_run)
    return client, agent


def test_run_once_reviews_all_unread(tmp_path):
    client, agent = _build(tmp_path)
    result = agent.run_once(max_results=10)
    assert result.reviewed == 6
    assert result.notified >= 1
    # The urgent email should have triggered a notify.
    assert any(review.category == "urgent" and review.notify for _, review in result.items)


def test_actions_are_applied_to_client(tmp_path):
    client, agent = _build(tmp_path)
    agent.run_once(max_results=10)
    # Newsletter (msg-004) should have been archived.
    assert ("msg-004", "archive", None) in client.applied
    # Urgent (msg-001) should have been starred.
    assert ("msg-001", "star", None) in client.applied


def test_dry_run_applies_nothing(tmp_path):
    client, agent = _build(tmp_path, dry_run=True)
    result = agent.run_once(max_results=10)
    assert client.applied == []
    assert result.reviewed == 6


def test_digest_file_written(tmp_path):
    _, agent = _build(tmp_path)
    agent.run_once(max_results=10)
    digest = (tmp_path / "digest.md").read_text()
    assert "Gmail Agent digest" in digest
    assert "need your attention" in digest
