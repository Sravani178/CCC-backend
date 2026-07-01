from app.models.engineering_models import EngineeringSnapshot
from app.models.trend_models import TrendModel
from app.utils.logger import logger


class TrendService:
    """
    Engineering Trend Service.

    Compares the latest EngineeringSnapshot with the
    previously stored snapshot.

    Produces a TrendModel consumed by the AI layer.
    """

    def execute(
        self,
        snapshot: EngineeringSnapshot,
        previous_snapshot: dict | None
    ) -> TrendModel:

        #
        # First execution
        #

        if previous_snapshot is None:

            logger.info(
                "No previous snapshot found."
            )

            return TrendModel(
                status="stable",
                changes=[
                    "No historical data available."
                ]
            )

        previous = previous_snapshot.get(
            "signals",
            {}
        ).get(
            "github",
            {}
        )

        current = snapshot.github

        previous_score = previous.get(
            "engineering_score",
            0
        )

        previous_commits = previous.get(
            "commits",
            0
        )

        previous_prs = previous.get(
            "merged_prs",
            0
        )

        previous_open_issues = previous.get(
            "open_issues",
            0
        )

        score_change = (
            current.engineering_score
            - previous_score
        )

        commit_change = (
            current.commits
            - previous_commits
        )

        merged_pr_change = (
            current.merged_prs
            - previous_prs
        )

        issue_change = (
            current.open_issues
            - previous_open_issues
        )

        changes = []

        #
        # Score
        #

        if score_change > 0:

            changes.append(
                f"Engineering score increased by {score_change}."
            )

        elif score_change < 0:

            changes.append(
                f"Engineering score decreased by {abs(score_change)}."
            )

        else:

            changes.append(
                "Engineering score unchanged."
            )

        #
        # Commits
        #

        if commit_change > 0:

            changes.append(
                f"Commits increased by {commit_change}."
            )

        elif commit_change < 0:

            changes.append(
                f"Commits decreased by {abs(commit_change)}."
            )

        else:

            changes.append(
                "Commit count unchanged."
            )

        #
        # Pull Requests
        #

        if merged_pr_change > 0:

            changes.append(
                f"Merged pull requests increased by {merged_pr_change}."
            )

        elif merged_pr_change < 0:

            changes.append(
                f"Merged pull requests decreased by {abs(merged_pr_change)}."
            )

        else:

            changes.append(
                "Merged pull requests unchanged."
            )

        #
        # Issues
        #

        if issue_change < 0:

            changes.append(
                f"Open issues reduced by {abs(issue_change)}."
            )

        elif issue_change > 0:

            changes.append(
                f"Open issues increased by {issue_change}."
            )

        else:

            changes.append(
                "Open issues unchanged."
            )

        #
        # Attendance
        #

        if snapshot.attendance.present:

            changes.append(
                f"Attendance recorded ({snapshot.attendance.hours:.2f} hrs)."
            )

        else:

            changes.append(
                "Attendance unavailable."
            )

        #
        # Overall status
        #

        positive = 0
        negative = 0

        if score_change > 0:
            positive += 1
        elif score_change < 0:
            negative += 1

        if commit_change > 0:
            positive += 1
        elif commit_change < 0:
            negative += 1

        if merged_pr_change > 0:
            positive += 1
        elif merged_pr_change < 0:
            negative += 1

        if issue_change < 0:
            positive += 1
        elif issue_change > 0:
            negative += 1

        if positive > negative:

            status = "improving"

        elif negative > positive:

            status = "declining"

        else:

            status = "stable"

        logger.debug(
            f"[Trend] Analysis: positive={positive}, negative={negative}, status={status}"
        )

        logger.debug(
            f"[Trend] Score: {previous_score} → {current.engineering_score} (Δ{score_change:+d}), "
            f"Commits: {previous_commits} → {current.commits} (Δ{commit_change:+d}), "
            f"PRs: {previous_prs} → {current.merged_prs} (Δ{merged_pr_change:+d}), "
            f"Issues: {previous_open_issues} → {current.open_issues} (Δ{issue_change:+d})"
        )

        logger.info(
            f"Trend calculated: status={status}"
        )

        return TrendModel(

            status=status,

            changes=changes,

            score_change=score_change,

            commit_change=commit_change,

            merged_pr_change=merged_pr_change,

            issue_change=issue_change

        )