from app.agent.agent_scheduler_service import AgentSchedulerService
from app.storage.agent_store import AgentStore


class FakeSlackAgent:
    def send_eod_checkin(
        self,
        engineer_slack_id,
        engineer_name,
        stated_intent=None
    ):
        return {
            "success": True,
            "engineer": engineer_name,
            "message_ts": "123.456",
            "sent_at": "2026-06-30T17:30:00"
        }


def test_eod_checkin_send_increments_sent_history(tmp_path):
    service = AgentSchedulerService.__new__(
        AgentSchedulerService
    )
    service.slack_agent = FakeSlackAgent()
    service.store = AgentStore(tmp_path)

    results = service.run_eod_checkins(
        [
            {
                "name": "Sam",
                "slack_id": "U123"
            }
        ]
    )

    assert results[0]["success"] is True
    assert service.store.status_summary()["sent_checkins"] == 1
    assert service.store._load(service.store.sent_file)[0]["checkin_type"] == "eod"
