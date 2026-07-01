from app.models.github_models import (
    RepoModel,
    CommitModel,
    PullRequestModel,
    IssueModel
)


def test_repo_model():

    repo = RepoModel(
        name="repo",
        owner="user",
        private=False,
        default_branch="main",
        html_url="url"
    )

    assert repo.name == "repo"


def test_commit_model():

    commit = CommitModel(
        sha="abc",
        author="sravani",
        message="test"
    )

    assert commit.author == "sravani"


def test_pr_model():

    pr = PullRequestModel(
        number=1,
        title="PR",
        state="open",
        author="user",
        created_at="today",
        merged=False
    )

    assert pr.number == 1


def test_issue_model():

    issue = IssueModel(
        number=1,
        title="Issue",
        state="open",
        author="user"
    )

    assert issue.title == "Issue"