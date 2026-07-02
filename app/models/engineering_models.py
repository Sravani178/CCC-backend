from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from app.models.ai_models import AIReportModel
from app.models.trend_models import TrendModel


@dataclass
class GitHubSignal:
    """
    Represents engineering signals collected from GitHub.
    """

    commits: int = 0

    merged_prs: int = 0

    open_prs: int = 0

    closed_prs: int = 0

    open_issues: int = 0

    closed_issues: int = 0

    engineering_score: int = 0

    average_pr_cycle_hours: Optional[float] = None

    average_review_turnaround_hours: Optional[float] = None

    stale_open_prs: int = 0

    commit_cadence_by_day: dict = field(default_factory=dict)

    contributors: dict = field(default_factory=dict)

    collection_status: str = "ok"

    collection_error: Optional[str] = None

    def to_dict(self) -> dict:

        return {

            "commits": self.commits,

            "merged_prs": self.merged_prs,

            "open_prs": self.open_prs,

            "closed_prs": self.closed_prs,

            "open_issues": self.open_issues,

            "closed_issues": self.closed_issues,

            "engineering_score": self.engineering_score,

            "average_pr_cycle_hours": self.average_pr_cycle_hours,

            "average_review_turnaround_hours": self.average_review_turnaround_hours,

            "stale_open_prs": self.stale_open_prs,

            "commit_cadence_by_day": self.commit_cadence_by_day,

            "contributors": self.contributors,

            "collection_status": self.collection_status,

            "collection_error": self.collection_error

        }


@dataclass
class AttendanceSignal:
    """
    Engineering attendance signal.

    Week 3:
        Mock values.

    Week 4:
        Biometric API.

    """

    present: bool = False

    check_in: Optional[str] = None

    check_out: Optional[str] = None

    hours: float = 0.0

    status: str = "Unavailable"

    def to_dict(self):

        return {

            "present": self.present,

            "check_in": self.check_in,

            "check_out": self.check_out,

            "hours": self.hours,

            "status": self.status

        }


@dataclass
class TaskSignal:
    """
    Placeholder for future task tracker integration.
    """

    assigned: int = 0

    completed: int = 0

    overdue: int = 0

    blocked: int = 0

    def to_dict(self):

        return {

            "assigned": self.assigned,

            "completed": self.completed,

            "overdue": self.overdue,

            "blocked": self.blocked

        }


@dataclass
class InfraSignal:
    """
    Placeholder for infrastructure health.

    Future:
        Jenkins
        SonarQube
        Grafana
        Prometheus
    """

    healthy: bool = True

    incidents: int = 0

    build_success_rate: float = 100.0

    def to_dict(self):

        return {

            "healthy": self.healthy,

            "incidents": self.incidents,

            "build_success_rate": self.build_success_rate

        }


InfrastructureSignal = InfraSignal


@dataclass
class EngineeringSnapshot:
    """
    Central domain model of the Engineering Intelligence Platform.

    Every service works with this model.

    SignalService
        ↓

    TrendService
        ↓

    AIService
        ↓

    DashboardBuilder

    """

    repository: str

    owner: str

    github: GitHubSignal = field(

        default_factory=GitHubSignal

    )

    attendance: AttendanceSignal = field(

        default_factory=AttendanceSignal

    )

    tasks: TaskSignal = field(

        default_factory=TaskSignal

    )

    infrastructure: InfraSignal = field(

        default_factory=InfraSignal

    )

    trend: Optional[TrendModel] = None

    ai: Optional[AIReportModel] = None

    generated_at: str = field(

        default_factory=lambda: datetime.now().isoformat()

    )

    def to_dict(self):

        return {

            "repository": {

                "name": self.repository,

                "owner": self.owner

            },

            "signals": {

                "github": self.github.to_dict(),

                "attendance": self.attendance.to_dict(),

                "tasks": self.tasks.to_dict(),

                "infrastructure": self.infrastructure.to_dict()

            },

            "trend":

                self.trend.to_dict()

                if self.trend

                else {},

            "ai": {

                "summary":

                    self.ai.summary

                    if self.ai

                    else "",

                "recommendations":

                    self.ai.recommendations

                    if self.ai

                    else []

            },

            "generated_at":

                self.generated_at

        }
