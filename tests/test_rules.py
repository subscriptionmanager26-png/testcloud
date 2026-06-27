from gmail_agent.models import ActionType, Email, Priority
from gmail_agent.reasoning.rules import RuleBasedReasoner


def _email(subject: str, body: str = "", sender: str = "a@b.com") -> Email:
    return Email(id="x", thread_id="t", sender=sender, subject=subject, snippet=body, body=body)


def test_urgent_is_high_priority_and_notifies():
    r = RuleBasedReasoner().review(_email("URGENT: verify your account", "suspicious sign-in"))
    assert r.priority is Priority.HIGH
    assert r.category == "urgent"
    assert r.notify is True
    assert any(a.type is ActionType.STAR for a in r.actions)


def test_finance_is_labelled_and_notifies():
    r = RuleBasedReasoner().review(_email("Your invoice #123", "payment receipt billing"))
    assert r.category == "finance"
    assert r.notify is True
    assert any(a.type is ActionType.LABEL and a.value == "Agent/Finance" for a in r.actions)


def test_newsletter_is_archived_and_not_notified():
    r = RuleBasedReasoner().review(_email("Weekly digest", "newsletter unsubscribe"))
    assert r.category == "newsletter"
    assert r.notify is False
    assert any(a.type is ActionType.ARCHIVE for a in r.actions)
    assert any(a.type is ActionType.MARK_READ for a in r.actions)


def test_reply_thread_drafts_reply():
    r = RuleBasedReasoner().review(_email("Re: Proposal follow-up", "thanks for the proposal"))
    assert r.category == "personal"
    assert any(a.type is ActionType.DRAFT_REPLY for a in r.actions)


def test_general_email_only_labelled():
    r = RuleBasedReasoner().review(_email("Tips for your workspace", "templates and shortcuts"))
    assert r.category == "general"
    assert r.notify is False
    assert [a.type for a in r.actions] == [ActionType.LABEL]
