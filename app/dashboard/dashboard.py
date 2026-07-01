from datetime import datetime

from app.models.ai_models import AIReportModel
from app.models.engineering_models import EngineeringSnapshot
from app.models.trend_models import TrendModel


class DashboardBuilder:
    """
    Builds the final Engineering Dashboard.

    This is the ONLY place responsible for
    assembling the JSON returned to FastAPI,
    Slack and the frontend.
    """

    def build(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        ai_report: AIReportModel
    ) -> dict:

        return {

            "repository": {

                "name": snapshot.repository,

                "owner": snapshot.owner

            },

            "signals": {

                "github": snapshot.github.to_dict(),

                "attendance": snapshot.attendance.to_dict(),

                "tasks": snapshot.tasks.to_dict(),

                "infrastructure": snapshot.infrastructure.to_dict()

            },

            "trend": trend.to_dict(),

            "ai": {

                "summary": ai_report.summary,

                "recommendations": ai_report.recommendations

            },

            "generated_at": datetime.now().isoformat()

        }