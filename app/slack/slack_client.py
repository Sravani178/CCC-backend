from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from app.config import ( SLACK_BOT_TOKEN , SLACK_CHANNEL_ID )
from app.utils.logger import logger


class SlackClientWrapper:

    def __init__(self):

        self.client = WebClient(
            token=SLACK_BOT_TOKEN
        )

    def auth_test(self):

        logger.info("Authenticating with Slack...")

        try:

            response = self.client.auth_test()

            logger.info("Slack authentication successful.")

            return response.data

        except SlackApiError as e:

            logger.error(
                f"Slack authentication failed: {e.response['error']}"
            )

            raise Exception(
                f"Slack Auth Failed: {e.response['error']}"
            )

    def post_message(
        self,
        
        message: str,
        channel_id: str | None = None
    ):

        channel = channel_id or SLACK_CHANNEL_ID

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

            return response.data

        except SlackApiError as e:

            logger.error(
                f"Slack message failed: {e.response['error']}"
            )

            raise Exception(
                f"Slack Post Failed: {e.response['error']}"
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

            return response.data

        except SlackApiError as e:

            logger.error(
                f"Slack direct message failed: {e.response['error']}"
            )

            raise Exception(
                f"Slack DM Failed: {e.response['error']}"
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

            logger.error(
                f"Slack read failed: {e.response['error']}"
            )

            raise Exception(
                f"Slack Read Failed: {e.response['error']}"
            )
