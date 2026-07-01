from __future__ import annotations

from app.agent.engagement_detection_service import EngagementDetectionService
from app.attendance.attendance_service import AttendanceService
from app.models.engineering_models import EngineeringSnapshot, GitHubSignal
from app.storage.agent_store import AgentStore
from app.utils.logger import logger


class DisengagementAutomationService:
    """
    Builds supportive disengagement signals from real available sources.

    Sources used now:
    - Excel attendance records
    - GitHub contributor trend deltas
    - Stored Slack check-in responses
    """

    def __init__(self):

        self.detector = EngagementDetectionService()

        self.agent_store = AgentStore()

    def analyze(
        self,
        snapshot: EngineeringSnapshot,
        historical_snapshots: list[dict]
    ) -> dict:

        try:

            attendance_records = [
                record.to_dict()
                for record in AttendanceService().get_all_records()
            ]

        except Exception as exc:

            logger.warning(
                f"[Disengagement] Attendance unavailable: {exc}"
            )

            attendance_records = []

        engineers = sorted(
            set(snapshot.github.contributors.keys()).union(
                record.get("employee")
                for record in attendance_records
                if record.get("employee")
            )
        )

        signals = []

        for engineer in engineers:

            attendance_7d = [
                {
                    **record,
                    "check_in_time": record.get("check_in")
                }
                for record in attendance_records
                if record.get("employee") == engineer
            ]

            check_in_data = self._checkin_data_for_engineer(
                engineer
            )

            engineer_snapshot = self._snapshot_for_engineer(
                snapshot,
                engineer
            )

            engineer_history = self._history_for_engineer(
                historical_snapshots,
                engineer
            )

            engagement = self.detector.analyze_engagement(
                engineer=engineer,
                snapshot=engineer_snapshot,
                historical_snapshots=engineer_history,
                attendance_7d=attendance_7d,
                check_in_data_7d=check_in_data
            )

            should_check_in = self.detector.should_trigger_disengagement_checkin(
                engagement
            )

            signals.append({
                "engineer": engineer,
                "engagement": engagement.to_dict(),
                "supportive_checkin_recommended": should_check_in,
                "reason": (
                    self.detector.get_disengagement_reason(engagement)
                    if should_check_in
                    else ""
                )
            })

        return {
            "mode": "supportive_detection_no_auto_escalation",
            "signals": signals,
            "recommended_checkins": [
                signal
                for signal in signals
                if signal["supportive_checkin_recommended"]
            ]
        }

    def _checkin_data_for_engineer(
        self,
        engineer: str
    ) -> list[dict]:

        intents = [
            intent
            for intent in self.agent_store.list_intents()
            if intent.get("engineer") == engineer
        ]

        return [
            {
                "responded": True,
                "tone": intent.get("tone", "neutral")
            }
            for intent in intents[-7:]
        ]

    @staticmethod
    def _snapshot_for_engineer(
        snapshot: EngineeringSnapshot,
        engineer: str
    ) -> EngineeringSnapshot:

        contributor = snapshot.github.contributors.get(
            engineer,
            {}
        )

        github = GitHubSignal(
            commits=contributor.get("commits", 0),
            merged_prs=contributor.get("prs_merged", 0),
            open_prs=0,
            closed_prs=0,
            open_issues=contributor.get("issues_opened", 0),
            closed_issues=0,
            engineering_score=snapshot.github.engineering_score
        )

        return EngineeringSnapshot(
            repository=snapshot.repository,
            owner=snapshot.owner,
            github=github,
            attendance=snapshot.attendance,
            tasks=snapshot.tasks,
            infrastructure=snapshot.infrastructure
        )

    @staticmethod
    def _history_for_engineer(
        historical_snapshots: list[dict],
        engineer: str
    ) -> list[dict]:

        history = []

        for snapshot in historical_snapshots:

            contributor = (
                snapshot
                .get("signals", {})
                .get("github", {})
                .get("contributors", {})
                .get(engineer, {})
            )

            history.append({
                "signals": {
                    "github": {
                        "commits": contributor.get("commits", 0)
                    }
                }
            })

        return history
