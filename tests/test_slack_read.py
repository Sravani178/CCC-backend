from app.slack.slack_client import (
    SlackClientWrapper
)

from app.config import (
    SLACK_CHANNEL_ID
)


def main():

    print(
        "Reading Slack channel..."
    )

    client = SlackClientWrapper()

    messages = client.read_channel_history(
        SLACK_CHANNEL_ID,
        limit=10
    )

    print(
        f"\nMESSAGES RETRIEVED: {len(messages)}\n"
    )

    for idx, msg in enumerate(messages, start=1):

        text = msg.get(
            "text",
            "[NO TEXT]"
        )

        print(
            f"Message #{idx}"
        )

        print(
            f"Text: {text}"
        )

        print("-" * 50)


if __name__ == "__main__":
    main()