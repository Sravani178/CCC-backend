from app.models.engineering_models import GitHubSignal
from app.services.health_check_service import HealthCheckService
from app.services.validation_service import ErrorRecoveryService


def test_slack_health_unhealthy_on_invalid_auth(monkeypatch):
    class FakeSlackClient:
        def auth_test(self):
            return {
                "success": False,
                "reason": "invalid_auth"
            }

    monkeypatch.setattr(
        "app.slack.slack_client.SlackClientWrapper",
        FakeSlackClient
    )

    health = HealthCheckService()._check_slack()

    assert health.name == "slack"
    assert health.status == "unhealthy"
    assert health.last_error == "invalid_auth"


def test_default_github_snapshot_exposes_fallback_status():
    snapshot = ErrorRecoveryService.get_default_snapshot(
        "owner",
        "repo"
    )

    assert snapshot.github.collection_status == "fallback"
    assert snapshot.github.collection_error
    assert snapshot.github.commits == 0
    assert snapshot.github.engineering_score == 50


def test_github_signal_to_dict_includes_collection_status():
    payload = GitHubSignal(
        commits=1,
        engineering_score=3,
        collection_status="ok",
        collection_error=None
    ).to_dict()

    assert payload["collection_status"] == "ok"
    assert payload["collection_error"] is None
