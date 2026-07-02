from app.github.github_client import GitHubClient

from app.utils.logger import logger
from datetime import datetime, timezone
from collections import Counter, defaultdict


class ProductivityEngine:

    def __init__(self, owner, repo):

        self.owner = owner
        self.repo = repo

        self.client = GitHubClient()

    def calculate_score(

        self,
        commits,
        merged_prs,
        open_prs,
        closed_issues,
        open_issues
    ):

        commit_score = min(commits * 3, 30)

        pr_score = min(
            merged_prs * 15 +
            open_prs * 5,
            30
        )

        issue_score = min(
            closed_issues * 5 +
            open_issues,
            20
        )

        activity_bonus = 0

        if commits > 0:

            if merged_prs + open_prs > 0:

                if closed_issues + open_issues > 0:

                    activity_bonus = 20

        total = (
            commit_score +
            pr_score +
            issue_score +
            activity_bonus
        )

        return min(total, 100)

    def get_metrics(self):

        commits = self.client.get_commits(

            self.owner,
            self.repo,
            per_page=100
        )

        prs = self.client.get_pull_requests(

            self.owner,
            self.repo,
            state="all",
            per_page=100
        )

        issues = self.client.get_issues(

            self.owner,
            self.repo,
            state="all",
            per_page=100
        )

        total_commits = len(commits)

        merged_prs = len(

            [

                pr

                for pr in prs

                if pr.merged
            ]
        )

        open_prs = len(

            [

                pr

                for pr in prs

                if pr.state == "open"
            ]
        )

        closed_prs = len(

            [

                pr

                for pr in prs

                if pr.state == "closed"
            ]
        )

        open_issues = len(

            [

                issue

                for issue in issues

                if issue.state == "open"
            ]
        )

        closed_issues = len(

            [

                issue

                for issue in issues

                if issue.state == "closed"
            ]
        )

        score = self.calculate_score(

            total_commits,

            merged_prs,

            open_prs,

            closed_issues,

            open_issues
        )

        logger.info(

            f"Engineering Score = {score}"
        )

        pr_cycle_hours = self._average_pr_cycle_hours(prs)

        review_turnaround_hours = self._average_review_turnaround_hours(prs)

        stale_open_prs = self._count_stale_open_prs(prs)

        commit_cadence_by_day = self._commit_cadence_by_day(commits)

        contributors = self._contributor_summary(
            commits=commits,
            prs=prs,
            issues=issues
        )

        return {

            "commits": total_commits,

            "merged_prs": merged_prs,

            "open_prs": open_prs,

            "closed_prs": closed_prs,

            "open_issues": open_issues,

            "closed_issues": closed_issues,

            "engineering_score": score,

            "average_pr_cycle_hours": pr_cycle_hours,

            "average_review_turnaround_hours": review_turnaround_hours,

            "stale_open_prs": stale_open_prs,

            "commit_cadence_by_day": commit_cadence_by_day,

            "contributors": contributors,

            "collection_status": "ok",

            "collection_error": None
        }

    @staticmethod
    def _parse_github_time(value: str | None):

        if not value:

            return None

        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    def _average_pr_cycle_hours(self, prs):

        durations = []

        for pr in prs:

            if not pr.merged_at:

                continue

            created = self._parse_github_time(pr.created_at)

            merged = self._parse_github_time(pr.merged_at)

            if created and merged:

                durations.append(
                    (merged - created).total_seconds() / 3600
                )

        if not durations:

            return None

        return round(
            sum(durations) / len(durations),
            2
        )

    def _average_review_turnaround_hours(self, prs):

        durations = []

        for pr in prs:

            if not pr.first_reviewed_at:

                continue

            created = self._parse_github_time(pr.created_at)

            reviewed = self._parse_github_time(pr.first_reviewed_at)

            if created and reviewed:

                durations.append(
                    (reviewed - created).total_seconds() / 3600
                )

        if not durations:

            return None

        return round(
            sum(durations) / len(durations),
            2
        )

    def _count_stale_open_prs(
        self,
        prs,
        stale_after_hours: int = 48
    ):

        now = datetime.now(timezone.utc)

        stale = 0

        for pr in prs:

            if pr.state != "open":

                continue

            updated = self._parse_github_time(
                pr.updated_at or pr.created_at
            )

            if not updated:

                continue

            age_hours = (now - updated).total_seconds() / 3600

            if age_hours >= stale_after_hours:

                stale += 1

        return stale

    def _commit_cadence_by_day(self, commits):

        counts = Counter()

        for commit in commits:

            parsed = self._parse_github_time(commit.date)

            if parsed:

                counts[parsed.date().isoformat()] += 1

        return dict(
            sorted(counts.items())
        )

    def _contributor_summary(
        self,
        commits,
        prs,
        issues
    ):

        summary = defaultdict(
            lambda: {
                "commits": 0,
                "prs_opened": 0,
                "prs_merged": 0,
                "issues_opened": 0
            }
        )

        for commit in commits:

            summary[commit.author]["commits"] += 1

        for pr in prs:

            summary[pr.author]["prs_opened"] += 1

            if pr.merged:

                summary[pr.author]["prs_merged"] += 1

        for issue in issues:

            summary[issue.author]["issues_opened"] += 1

        return dict(summary)
