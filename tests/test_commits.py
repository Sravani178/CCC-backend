from app.github.github_client import GitHubClient

OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("Fetching commits...")
    print()

    client = GitHubClient()

    commits = client.get_commits(
        OWNER,
        REPO,
        per_page=10
    )

    print(f"COMMITS RETRIEVED: {len(commits)}")

    for index, commit in enumerate(
        commits,
        start=1
    ):

        print()
        print(f"Commit #{index}")

        print(f"SHA     : {commit.sha[:7]}")
        print(f"Author  : {commit.author}")
        print(f"Message : {commit.message}")

        print("-" * 50)


if __name__ == "__main__":
    main()