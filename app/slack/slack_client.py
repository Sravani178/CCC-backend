from typing import Any

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from app.config import (SLACK_BOT_TOKEN, SLACK_CHANNEL_ID)
from app.utils.logger import logger


class SlackClientWrapper:
    """
    Thin Slack SDK adapter that normalizes Slack API responses.

    FastAPI services should receive plain dictionaries from this class instead
    of raw Slack SDK exceptions. This keeps endpoint responses predictable when
    Slack returns operational errors such as invalid_auth, channel_not_found,
    not_in_channel, or missing_scope.
    """

    def __init__(self):

        self.client = WebClient(
            token=SLACK_BOT_TOKEN
        )

    def _success_response(self, response: Any) -> dict:
        """
        Convert a Slack SDK response into a stable success dictionary.

        Args:
            response: Slack SDK response object.

        Returns:
            Dictionary containing success flag and Slack response data.
        """

        data = dict(getattr(response, "data", response))

        data.setdefault(
            "success",
            True
        )

        return data

    def _error_response(
        self,
        error: SlackApiError,
        operation: str
    ) -> dict:
        """
        Convert SlackApiError into a stable failure dictionary.

        Args:
            error: Slack SDK exception.
            operation: Human-readable operation name for logs.

        Returns:
            Dictionary with success:false and reason set to Slack error code.
        """

        reason = error.response.get(
            "error",
            "slack_api_error"
        )

        logger.error(
            f"Slack {operation} failed: {reason}"
        )

        return {
            "success": False,
            "reason": reason
        }

    def auth_test(self):

        logger.info("Authenticating with Slack...")

        try:

            response = self.client.auth_test()

            logger.info("Slack authentication successful.")

            return self._success_response(
                response
            )

        except SlackApiError as e:

            return self._error_response(
                e,
                "authentication"
            )

    def post_message(
        self,
        message: str,
        channel_id: str | None = None
    ):
        """
        Post a Slack channel message.

        Args:
            message: Message body. For compatibility with older scripts, this
                can also be a channel ID when channel_id contains the message.
            channel_id: Optional Slack channel ID/name. Defaults to configured
                SLACK_CHANNEL_ID.

        Returns:
            Stable response dict. Slack API failures return
            {"success": false, "reason": "<slack_error_code>"}.
        """

        if (
            channel_id
            and message.startswith(("C", "G", "#"))
            and not channel_id.startswith(("C", "G", "#"))
        ):

            message, channel_id = channel_id, message

        channel = channel_id or SLACK_CHANNEL_ID

        if not channel:

            logger.warning(
                "Slack channel is not configured."
            )

            return {
                "success": False,
                "reason": "missing_channel"
            }

        logger.info(
            f"Sending message to channel: {channel}"
        )

        try:

            response = self.client.chat_postMessage(
                channel=channel,
                text=message
            )

            logger.info(
                "Slack message sent successfully."
            )

            return self._success_response(
                response
            )

        except SlackApiError as e:

            return self._error_response(
                e,
                "message post"
            )

    def post_direct_message(
        self,
        user_id: str,
        message: str
    ):

        logger.info(
            f"Sending direct message to user: {user_id}"
        )

        try:

            response = self.client.chat_postMessage(
                channel=user_id,
                text=message
            )

            logger.info(
                "Slack direct message sent successfully."
            )

            return self._success_response(
                response
            )

        except SlackApiError as e:

            return self._error_response(
                e,
                "direct message"
            )

    def read_channel_history(
        self,
        channel_id=SLACK_CHANNEL_ID,
        limit=20
    ):

        logger.info(
            f"Reading Slack history from {channel_id}"
        )

        try:

            response = self.client.conversations_history(

                channel=channel_id,

                limit=limit

            )

            logger.info(
                f"Retrieved {len(response['messages'])} messages."
            )

            return response["messages"]

        except SlackApiError as e:

            return self._error_response(
                e,
                "history read"
            )
