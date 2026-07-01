from app.github.github_client import GitHubClient

OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("Fetching pull requests...")
    print()

    client = GitHubClient()

    prs = client.get_pull_requests(
        OWNER,
        REPO,
        state="all",
        per_page=20
    )

    print(f"PULL REQUESTS RETRIEVED: {len(prs)}")

    for pr in prs:

        print()
        print(f"PR #{pr.number}")
        print(f"Title      : {pr.title}")
        print(f"State      : {pr.state}")
        print(f"Author     : {pr.author}")
        print(f"Created At : {pr.created_at}")
        print(f"Merged     : {pr.merged}")

        print("-" * 60)


if __name__ == "__main__":
    main()