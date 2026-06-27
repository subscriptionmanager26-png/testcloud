from gmail_agent.agent import Agent
from gmail_agent.gmail.mock import MockGmailClient
from gmail_agent.notifier import Notifier
from gmail_agent.reasoning.rules import RuleBasedReasoner
from gmail_agent.state import StateStore


def _agent(tmp_path, dry_run=False):
    client = MockGmailClient()
    notifier = Notifier(digest_file=str(tmp_path / "digest.md"))
    state = StateStore(str(tmp_path / "state.json"))
    return client, Agent(client, RuleBasedReasoner(), notifier, dry_run=dry_run, state=state)


def test_state_store_roundtrip(tmp_path):
    path = tmp_path / "state.json"
    store = StateStore(str(path))
    assert store.is_processed("a") is False
    store.mark_processed("a")
    store.save()

    reloaded = StateStore(str(path))
    assert reloaded.is_processed("a") is True


def test_second_run_skips_already_handled(tmp_path):
    client, agent = _agent(tmp_path)
    first = agent.run_once(max_results=10)
    assert first.reviewed == 6
    actions_after_first = list(client.applied)

    second = agent.run_once(max_results=10)
    assert second.reviewed == 0
    assert second.notified == 0
    # msg-004 (newsletter) was marked read on pass 1, so it is no longer fetched as unread;
    # the remaining 5 still-unread emails are all recognized as already handled.
    assert second.skipped == 5
    # No new actions were taken on the second pass.
    assert client.applied == actions_after_first


def test_idempotency_persists_across_process_restart(tmp_path):
    # First "process".
    client1, agent1 = _agent(tmp_path)
    agent1.run_once(max_results=10)

    # Simulate a restart: brand-new client + agent, same state file.
    client2 = MockGmailClient()
    notifier = Notifier(digest_file=str(tmp_path / "digest.md"))
    state = StateStore(str(tmp_path / "state.json"))
    agent2 = Agent(client2, RuleBasedReasoner(), notifier, state=state)

    result = agent2.run_once(max_results=10)
    assert result.reviewed == 0
    assert result.skipped == 6
    assert client2.applied == []  # nothing re-done after restart


def test_dry_run_does_not_persist_state(tmp_path):
    client, agent = _agent(tmp_path, dry_run=True)
    agent.run_once(max_results=10)
    # Dry run must remain repeatable: state file should not mark anything processed.
    reloaded = StateStore(str(tmp_path / "state.json"))
    assert reloaded.is_processed("msg-001") is False
