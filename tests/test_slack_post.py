from app.slack.slack_client import (
    SlackClientWrapper
)

from app.config import (
    SLACK_CHANNEL_ID
)


def main():

    print(
        "Posting test message..."
    )

    client = SlackClientWrapper()

    result = client.post_message(
        SLACK_CHANNEL_ID,
        "✅ CCC Intern C Slack Integration Successful"
    )

    print(
        "\nMESSAGE SENT"
    )

    print(
        f"Timestamp: {result['ts']}"
    )


if __name__ == "__main__":
    main()