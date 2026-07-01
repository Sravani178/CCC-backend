from app.slack.slack_client import (
    SlackClientWrapper
)


def main():

    print(
        "Testing Slack Authentication..."
    )

    client = SlackClientWrapper()

    result = client.auth_test()

    print("\nAUTH SUCCESS")

    print(
        f"Workspace : {result['team']}"
    )

    print(
        f"Bot User  : {result['user']}"
    )


if __name__ == "__main__":
    main()