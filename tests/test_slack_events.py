import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient

from app.main import app
from app.slack.signature import SlackSignatureVerifier


def _signature(secret: str, timestamp: str, body: bytes) -> str:

    base = b"v0:" + timestamp.encode("utf-8") + b":" + body

    return "v0=" + hmac.new(
        secret.encode("utf-8"),
        base,
        hashlib.sha256
    ).hexdigest()


def test_slack_signature_verifier_accepts_valid_signature():

    secret = "test-secret"

    body = b'{"type":"url_verification"}'

    timestamp = str(int(time.time()))

    verifier = SlackSignatureVerifier(secret)

    assert verifier.verify(
        timestamp=timestamp,
        signature=_signature(secret, timestamp, body),
        body=body
    ) is True


def test_slack_url_verification(monkeypatch):

    secret = "test-secret"

    monkeypatch.setattr(
        "app.slack.signature.SLACK_SIGNING_SECRET",
        secret
    )

    body = json.dumps({
        "type": "url_verification",
        "challenge": "challenge-value"
    }).encode("utf-8")

    timestamp = str(int(time.time()))

    client = TestClient(app)

    response = client.post(
        "/api/slack/events",
        content=body,
        headers={
            "Content-Type": "application/json",
            "X-Slack-Request-Timestamp": timestamp,
            "X-Slack-Signature": _signature(secret, timestamp, body)
        }
    )

    assert response.status_code == 200

    assert response.json()["challenge"] == "challenge-value"
