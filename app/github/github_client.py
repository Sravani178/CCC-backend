import requests

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import GITHUB_TOKEN
from app.utils.logger import logger

from app.models.github_models import (
    RepoModel,
    CommitModel,
    PullRequestModel,
    IssueModel
)


class GitHubClient:

    BASE_URL = "https://api.github.com"

    def __init__(self):

        self.headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json"
        }

        retry_strategy = Retry(
            total=3,
            backoff_factor=2,
            status_forcelist=[
                429,
                500,
                502,
                503,
                504
            ]
        )

        adapter = HTTPAdapter(
            max_retries=retry_strategy
        )

        self.session = requests.Session()

        self.session.mount(
            "https://",
            adapter
        )

    def _check_rate_limit(self, response):

        remaining = response.headers.get(
            "X-RateLimit-Remaining"
        )

        if remaining == "0":

            reset_time = response.headers.get(
                "X-RateLimit-Reset"
            )

            raise Exception(
                f"GitHub rate limit exceeded. Reset at {reset_time}"
            )

    def authenticate(self):
        logger.info("Authenticating with GitHub...")
        logger.info("GitHub authentication successful")
        logger.error("GitHub authentication failed")
        try:

            response = self.session.get(
                f"{self.BASE_URL}/user",
                headers=self.headers,
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            if response.status_code == 401:

                raise Exception(
                    "Invalid GitHub Token"
                )

            response.raise_for_status()

            return response.json()

        except requests.exceptions.ConnectTimeout:

            raise Exception(
                "Connection timeout to GitHub"
            )

        except requests.exceptions.ReadTimeout:

            raise Exception(
                "GitHub response timeout"
            )

        except requests.exceptions.ConnectionError:

            raise Exception(
                "Unable to reach GitHub API"
            )

    def get_repo(self, owner, repo):
        logger.info(f"Fetching repository: {owner}/{repo}")
        logger.info(f"Repo fetched: {repo}")

        try:

            response = self.session.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}",
                headers=self.headers,
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            if response.status_code == 404:

                raise Exception(
                    f"Repository not found: {owner}/{repo}"
                )

            response.raise_for_status()

            data = response.json()

            return RepoModel(
                name=data["name"],
                owner=data["owner"]["login"],
                private=data["private"],
                default_branch=data["default_branch"],
                html_url=data["html_url"]
            )

        except requests.exceptions.ConnectTimeout:

            raise Exception(
                "Connection timeout to GitHub"
            )

        except requests.exceptions.ReadTimeout:

            raise Exception(
                "GitHub response timeout"
            )

        except requests.exceptions.ConnectionError:

            raise Exception(
                "Unable to reach GitHub API"
            )

    def get_commits(
        self,
        owner,
        repo,
        per_page=10
    ):
        logger.info(f"Fetching commits for: {owner}/{repo}")
        #logger.info(f"{len(commits)} commits fetched")

        try:

            response = self.session.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/commits",
                headers=self.headers,
                params={
                    "per_page": per_page
                },
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            if response.status_code == 404:

                raise Exception(
                    f"Repository not found: {owner}/{repo}"
                )

            response.raise_for_status()

            commits = []

            for item in response.json():

                commits.append(

                    CommitModel(
                        sha=item["sha"],
                        author=item["commit"]["author"]["name"],
                        message=item["commit"]["message"],
                        date=item["commit"]["author"].get("date", "")
                    )
                )
            #logger.info(f"Fetching commits for: {owner}/{repo}")
            logger.info(f"{len(commits)} commits fetched")

            return commits

        except requests.exceptions.ConnectTimeout:

            raise Exception(
                "Connection timeout to GitHub"
            )

        except requests.exceptions.ReadTimeout:

            raise Exception(
                "GitHub response timeout"
            )

        except requests.exceptions.ConnectionError:

            raise Exception(
                "Unable to reach GitHub API"
            )

    def get_pull_requests(
        self,
        owner,
        repo,
        state="all",
        per_page=20
    ):
        logger.info(f"Fetching pull requests for: {owner}/{repo}")
        #logger.info(f"Pull requests fetched: {len(prs)}")
        try:

            response = self.session.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/pulls",
                headers=self.headers,
                params={
                    "state": state,
                    "per_page": per_page
                },
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            response.raise_for_status()

            prs = []
            merged=0
            open_pr=0
            closed=0

            for item in response.json():

                

                model=PullRequestModel(
                        number=item["number"],
                        title=item["title"],
                        state=item["state"],
                        author=item["user"]["login"],
                        created_at=item["created_at"],
                        merged=item["merged_at"] is not None,
                        merged_at=item.get("merged_at"),
                        updated_at=item.get("updated_at", ""),
                        first_reviewed_at=self._get_first_review_time(
                            owner,
                            repo,
                            item["number"]
                        )
                    )
                prs.append(model)
                if model.merged:
                        merged+=1
                elif model.state=="open":
                        open_pr+=1
                else:
                        closed+=1

                
            #logger.info(f"Fetching pull requests for: {owner}/{repo}")

            logger.info(f"Pull requests fetched: {len(prs)}") 
            return prs
        except requests.exceptions.ConnectionError:

            raise Exception(
                "Unable to reach GitHub API"
            )

    def _get_first_review_time(
        self,
        owner,
        repo,
        pull_number
    ):

        try:

            response = self.session.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pull_number}/reviews",
                headers=self.headers,
                params={
                    "per_page": 30
                },
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            response.raise_for_status()

            submitted = [
                item.get("submitted_at")
                for item in response.json()
                if item.get("submitted_at")
            ]

            return sorted(submitted)[0] if submitted else None

        except Exception as exc:

            logger.warning(
                f"Unable to fetch PR reviews for #{pull_number}: {exc}"
            )

            return None

    def get_issues(
        self,
        owner,
        repo,
        state="all",
        per_page=20
    ):

        logger.info(f"Fetching issues for: {owner}/{repo}")
        #logger.info(f"Issues fetched: {len(issues)}")
        try:

            response = self.session.get(
                f"{self.BASE_URL}/repos/{owner}/{repo}/issues",
                headers=self.headers,
                params={
                    "state": state,
                    "per_page": per_page
                },
                timeout=(5, 30)
            )

            self._check_rate_limit(
                response
            )

            response.raise_for_status()

            issues = []
            open_issues=0
            closed_issues=0

            for item in response.json():

                if "pull_request" in item:
                    continue

                model=IssueModel(

                    
                        number=item["number"],
                        title=item["title"],
                        state=item["state"],
                        author=item["user"]["login"]
                    
                )
                issues.append(model)
                if model.state=="open":
                        open_issues+=1
                else:
                        closed_issues+=1
            #logger.info(f"Fetching issues for: {owner}/{repo}")

            logger.info(f"Issues fetched: {len(issues)}")
            return issues

        except requests.exceptions.ConnectionError:

            raise Exception(
                "Unable to reach GitHub API"
            )
