from slack_sdk.errors import SlackApiError

import app.services.dashboard_service as dashboard_service_module
from app.services.dashboard_service import DashboardService
from app.slack.message_builder import SlackMessageBuilder
from app.slack.slack_client import SlackClientWrapper


class FakeSlackClient:
    def __init__(
        self,
        response=None,
        error_code=None
    ):
        self.response = response or {
            "ok": True,
            "ts": "123.456"
        }
        self.error_code = error_code
        self.calls = []

    def chat_postMessage(
        self,
        **kwargs
    ):
        self.calls.append(
            kwargs
        )

        if self.error_code:
            raise SlackApiError(
                message="Slack API error",
                response={
                    "ok": False,
                    "error": self.error_code
                }
            )

        return self.response


def test_post_message_returns_reason_for_slack_api_error():
    client = SlackClientWrapper()
    client.client = FakeSlackClient(
        error_code="invalid_auth"
    )

    result = client.post_message(
        "hello",
        "C123"
    )

    assert result == {
        "success": False,
        "reason": "invalid_auth"
    }


def test_post_message_uses_channel_keyword():
    client = SlackClientWrapper()
    fake = FakeSlackClient()
    client.client = fake

    result = client.post_message(
        "hello",
        "C123"
    )

    assert result["success"] is True
    assert fake.calls[0]["channel"] == "C123"
    assert "channel_id" not in fake.calls[0]


def test_message_builder_handles_missing_dashboard_keys():
    message = SlackMessageBuilder().build(
        {
            "repository": {}
        }
    )

    assert "Engineering Productivity Report" in message
    assert "Unknown repository" in message
    assert "No AI summary available." in message


def test_dashboard_report_returns_clean_failure(monkeypatch):
    monkeypatch.setattr(
        dashboard_service_module,
        "SLACK_CHANNEL_ID",
        "C123"
    )

    service = DashboardService.__new__(
        DashboardService
    )
    service.get_dashboard = lambda: {
        "dashboard": {
            "repository": {
                "name": "repo"
            }
        }
    }
    service.message_builder = SlackMessageBuilder()
    service.slack = SlackClientWrapper()
    service.slack.client = FakeSlackClient(
        error_code="invalid_auth"
    )

    result = service.post_dashboard_report()

    assert result["success"] is False
    assert result["status"] == "failed"
    assert result["reason"] == "invalid_auth"
    assert result["slack"] == {
        "success": False,
        "reason": "invalid_auth"
    }
