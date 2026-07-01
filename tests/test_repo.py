from app.github.github_client import GitHubClient

OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("Connecting to GitHub...")
    print()

    client = GitHubClient()

    repo = client.get_repo(
        OWNER,
        REPO
    )

    print("REPOSITORY FOUND")

    print(f"Name            : {repo.name}")
    print(f"Owner           : {repo.owner}")
    print(f"Private         : {repo.private}")
    print(f"Default Branch  : {repo.default_branch}")
    print(f"URL             : {repo.html_url}")


if __name__ == "__main__":
    main()