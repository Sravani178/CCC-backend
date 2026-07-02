from app.productivity.metrics import ProductivityEngine
from app.attendance.attendance_service import AttendanceService

from app.models.engineering_models import (
    EngineeringSnapshot,
    GitHubSignal,
    AttendanceSignal
)

from app.utils.logger import logger


class SignalService:
    """
    Aggregates engineering signals from multiple sources.

    Current
    -------
    - GitHub
    - Attendance

    Future
    ------
    - Task Tracker
    - Infrastructure Health
    
    Logging
    -------
    - Provides detailed metrics for each signal source
    - Warns on data unavailability
    """

    def __init__(self, owner: str, repo: str, attendance_file: str | None = None):
        self.owner = owner
        self.repo = repo
        self.github = ProductivityEngine(owner, repo)
        self.attendance = AttendanceService(attendance_file)
        logger.debug(f"SignalService initialized for {owner}/{repo}")

    def collect(self) -> EngineeringSnapshot:
        logger.info("Collecting engineering signals...")

        # -----------------------------
        # GitHub
        # -----------------------------
        
        logger.debug("[Signals] Fetching GitHub metrics...")

        github_metrics = self.github.get_metrics()
        
        github_signal = GitHubSignal(
            commits=github_metrics["commits"],
            merged_prs=github_metrics["merged_prs"],
            open_prs=github_metrics["open_prs"],
            closed_prs=github_metrics["closed_prs"],
            open_issues=github_metrics["open_issues"],
            closed_issues=github_metrics["closed_issues"],
            engineering_score=github_metrics["engineering_score"],
            average_pr_cycle_hours=github_metrics.get("average_pr_cycle_hours"),
            average_review_turnaround_hours=github_metrics.get("average_review_turnaround_hours"),
            stale_open_prs=github_metrics.get("stale_open_prs", 0),
            commit_cadence_by_day=github_metrics.get("commit_cadence_by_day", {}),
            contributors=github_metrics.get("contributors", {}),
            collection_status=github_metrics.get("collection_status", "ok"),
            collection_error=github_metrics.get("collection_error")
        )

        logger.debug(
            f"[Signals] GitHub metrics collected: "
            f"commits={github_metrics['commits']}, "
            f"open_prs={github_metrics['open_prs']}, "
            f"score={github_metrics['engineering_score']}"
        )

        # -----------------------------
        # Attendance
        # -----------------------------
        
        logger.debug("[Signals] Fetching attendance data...")

        try:
            summary = self.attendance.attendance_summary()
            
            attendance_signal = AttendanceSignal(
                present=summary["present"] > 0,
                hours=summary["average_hours"],
                status="Present" if summary["present"] > 0 else "Absent"
            )

            logger.debug(
                f"[Signals] Attendance data collected: "
                f"present={summary['present']}, "
                f"absent={summary['absent']}, "
                f"avg_hours={summary['average_hours']}"
            )

        except Exception as exc:
            logger.warning(
                f"[Signals] Attendance data unavailable: {exc}"
            )

            attendance_signal = AttendanceSignal(
                present=False,
                hours=0.0,
                status="Unavailable"
            )

        # -----------------------------
        # Snapshot
        # -----------------------------
        
        snapshot = EngineeringSnapshot(
            repository=self.repo,
            owner=self.owner,
            github=github_signal,
            attendance=attendance_signal
        )

        logger.info(
            f"Engineering snapshot created for {self.repo} "
            f"(score={github_signal.engineering_score})"
        )

        return snapshot
