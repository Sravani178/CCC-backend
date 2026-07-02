from datetime import date

from app.models.agent_models import DailyIntent, DailyOutcome
from app.storage.agent_store import AgentStore


def test_agent_store_persists_intent_outcome_and_status(tmp_path):

    store = AgentStore(tmp_path)

    intent = DailyIntent(
        engineer="Sam",
        date=date.today(),
        intent="Finish API integration",
        blockers=[],
        tone="positive"
    )

    outcome = DailyOutcome(
        engineer="Sam",
        date=date.today(),
        outcome="Finished API integration",
        achieved_intent=True,
        sentiment="positive"
    )

    store.save_intent(intent)

    store.save_outcome(outcome)

    assert store.latest_intent("Sam")["intent"] == "Finish API integration"

    assert store.status_summary()["intent_responses"] == 1

    assert store.status_summary()["outcome_responses"] == 1


def test_agent_store_pending_reminders(tmp_path):

    store = AgentStore(tmp_path)

    store.record_daily_checkin_sent(
        {"name": "Sam", "slack_id": "U123"},
        {"success": True, "sent_at": "2026-06-30T10:00:00"}
    )

    pending = store.pending_reminders()

    assert len(pending) == 1

    store.record_reminder_sent("Sam")

    assert store.pending_reminders() == []


def test_agent_store_records_eod_checkin_sent(tmp_path):

    store = AgentStore(tmp_path)

    store.record_eod_checkin_sent(
        {"name": "Sam", "slack_id": "U123"},
        {"success": True, "sent_at": "2026-06-30T17:30:00"}
    )

    summary = store.status_summary()

    assert summary["sent_checkins"] == 1

    sent = store._load(store.sent_file)

    assert sent[0]["checkin_type"] == "eod"


def test_agent_store_closes_no_response_after_reminder(tmp_path):

    store = AgentStore(tmp_path)

    store.record_daily_checkin_sent(
        {"name": "Sam", "slack_id": "U123"},
        {"success": True, "sent_at": "2026-06-30T10:00:00"}
    )

    store.record_reminder_sent("Sam")

    closed = store.close_no_responses()

    assert len(closed) == 1

    assert store.status_summary()["closed_no_response"] == 1


def test_agent_store_consent(tmp_path):

    store = AgentStore(tmp_path)

    store.set_consent(
        engineer="Sam",
        slack_id="U123",
        opted_in=True
    )

    assert store.is_opted_in(engineer="Sam") is True

    assert store.is_opted_in(slack_id="U123") is True
