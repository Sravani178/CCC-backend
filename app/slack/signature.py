from __future__ import annotations

import hashlib
import hmac
import time

from app.config import SLACK_SIGNING_SECRET


class SlackSignatureVerifier:
    """
    Verifies Slack Events API requests.
    """

    def __init__(
        self,
        signing_secret: str | None = None
    ):

        self.signing_secret = signing_secret if signing_secret is not None else SLACK_SIGNING_SECRET

    def verify(
        self,
        timestamp: str | None,
        signature: str | None,
        body: bytes
    ) -> bool:

        if not self.signing_secret:

            return False

        if not timestamp or not signature:

            return False

        try:

            request_time = int(timestamp)

        except ValueError:

            return False

        if abs(time.time() - request_time) > 60 * 5:

            return False

        base = b"v0:" + timestamp.encode("utf-8") + b":" + body

        expected = "v0=" + hmac.new(
            self.signing_secret.encode("utf-8"),
            base,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(
            expected,
            signature
        )
