from app.github.github_client import GitHubClient


def main():

    print("Connecting to GitHub...")

    client = GitHubClient()

    user = client.authenticate()

    print("\nAUTH SUCCESS")

    print(f"Username : {user['login']}")

    print(f"GitHub ID : {user['id']}")

    print(f"Profile   : {user['html_url']}")


if __name__ == "__main__":
    main()