from app.github.github_client import GitHubClient

OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("Fetching issues...")
    print()

    client = GitHubClient()

    issues = client.get_issues(
        OWNER,
        REPO,
        state="all",
        per_page=20
    )

    print(f"ISSUES RETRIEVED: {len(issues)}")

    for issue in issues:

        print()
        print(f"Issue #{issue.number}")
        print(f"Title   : {issue.title}")
        print(f"State   : {issue.state}")
        print(f"Author  : {issue.author}")

        print("-" * 60)


if __name__ == "__main__":
    main()