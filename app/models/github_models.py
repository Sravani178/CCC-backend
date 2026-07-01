from dataclasses import dataclass


@dataclass
class RepoModel:

    name: str
    owner: str
    private: bool
    default_branch: str
    html_url: str


@dataclass
class CommitModel:

    sha: str
    author: str
    message: str
    date: str = ""


@dataclass
class PullRequestModel:

    number: int
    title: str
    state: str
    author: str
    created_at: str
    merged: bool
    merged_at: str | None = None
    updated_at: str = ""
    first_reviewed_at: str | None = None


@dataclass
class IssueModel:

    number: int
    title: str
    state: str
    author: str
