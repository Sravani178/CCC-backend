from app.models.github_models import CommitModel, PullRequestModel
from app.productivity.metrics import ProductivityEngine


def test_productivity_engine_rich_github_metrics():

    engine = ProductivityEngine("owner", "repo")

    prs = [
        PullRequestModel(
            number=1,
            title="PR",
            state="closed",
            author="sam",
            created_at="2026-06-29T10:00:00Z",
            merged=True,
            merged_at="2026-06-29T14:00:00Z",
            updated_at="2026-06-29T14:00:00Z",
            first_reviewed_at="2026-06-29T12:00:00Z"
        )
    ]

    commits = [
        CommitModel(
            sha="a",
            author="sam",
            message="work",
            date="2026-06-29T11:00:00Z"
        )
    ]

    assert engine._average_pr_cycle_hours(prs) == 4.0

    assert engine._average_review_turnaround_hours(prs) == 2.0

    assert engine._commit_cadence_by_day(commits) == {
        "2026-06-29": 1
    }
