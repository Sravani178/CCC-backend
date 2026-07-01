"""
CTO Dashboard Service - Executive-level insights for leadership.

Provides:
- Executive summary (key metrics at a glance)
- Team health score
- Risk indicators with severity
- Actionable recommendations
- Historical trends
- Alert prioritization
- Quick-access metrics
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.models.engineering_models import EngineeringSnapshot
from app.models.trend_models import TrendModel
from app.utils.logger import logger


@dataclass
class TeamHealthScore:
    """Overall team health metric for CTO."""

    score: float  # 0-100
    grade: str  # A, B, C, D, F
    status: str  # Excellent, Healthy, Moderate, Needs Attention, Critical
    trend: str  # improving, stable, declining
    last_updated: datetime


@dataclass
class ExecutiveAlert:
    """High-priority alert for CTO attention."""

    priority: str  # critical, high, medium, low
    title: str
    description: str
    affected_engineer: Optional[str]
    suggested_action: str
    metric: str
    current_value: str
    threshold: str
    created_at: datetime


class CTODashboardService:
    """
    Executive dashboard for CTOs.

    Transforms raw signals into actionable intelligence
    with focus on decision-making, not data dumping.

    Features:
    - Team health score (single metric)
    - Risk indicators (at-a-glance)
    - Prioritized alerts (action-oriented)
    - Trend comparisons (historical context)
    - Recommendations (specific next steps)
    - Blocker status (resolution tracking)
    """

    def __init__(self):

        logger.debug(
            "CTODashboardService initialized"
        )

    def _alert_to_dict(
        self,
        alert: ExecutiveAlert
    ) -> dict:

        return {
            "priority": alert.priority,
            "title": alert.title,
            "description": alert.description,
            "affected_engineer": alert.affected_engineer,
            "suggested_action": alert.suggested_action,
            "metric": alert.metric,
            "current_value": alert.current_value,
            "threshold": alert.threshold,
            "created_at": alert.created_at.isoformat()
        }

    def generate_cto_dashboard(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        intelligence,
        ai_report,
        historical_data: Optional[list] = None,
        team_members: Optional[list] = None
    ) -> dict:
        """
        Generate complete CTO dashboard.
        
        Returns executive summary, not raw data.
        """

        logger.info(
            "[CTO] Generating executive dashboard"
        )

        # Calculate team health
        health = self._calculate_team_health(
            snapshot=snapshot,
            trend=trend,
            intelligence=intelligence
        )

        # Generate alerts
        alerts = self._generate_executive_alerts(
            snapshot=snapshot,
            trend=trend,
            intelligence=intelligence,
            health=health
        )

        # Get recommendations
        recommendations = self._generate_recommendations(
            snapshot=snapshot,
            trend=trend,
            intelligence=intelligence,
            alerts=alerts
        )

        # Get key metrics
        key_metrics = self._extract_key_metrics(
            snapshot=snapshot,
            trend=trend,
            intelligence=intelligence
        )

        # Get historical trends
        trends = self._get_historical_trends(
            historical_data=historical_data
        )

        # Blocker status
        blocker_status = self._get_blocker_status(
            intelligence=intelligence
        )

        dashboard = {

            "generated_at": datetime.now().isoformat(),

            "team_health": {
                "score": health.score,
                "grade": health.grade,
                "status": health.status,
                "trend": health.trend,
                "last_updated": health.last_updated.isoformat()
            },

            "executive_summary": {
                "key_metrics": key_metrics,
                "critical_alerts": [
                    self._alert_to_dict(a)
                    for a in alerts
                    if a.priority == "critical"
                ],
                "high_priority_alerts": [
                    self._alert_to_dict(a)
                    for a in alerts
                    if a.priority == "high"
                ],
                "trend": trend.status,
                "velocity": f"{snapshot.github.commits} commits"
            },

            "alerts": [
                self._alert_to_dict(a)
                for a in alerts
            ],

            "recommendations": recommendations,

            "blocker_status": blocker_status,

            "trends": trends,

            "ai_insights": {
                "summary": ai_report.summary,
                "recommendations": ai_report.recommendations[:3]  # Top 3 for CTO
            },

            "quick_actions": self._get_quick_actions(
                alerts=alerts,
                recommendations=recommendations
            )

        }

        logger.info(
            f"[CTO] Dashboard generated: "
            f"health={health.score:.0f}, "
            f"alerts={len(alerts)}, "
            f"critical={len([a for a in alerts if a.priority == 'critical'])}"
        )

        return dashboard

    def _calculate_team_health(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        intelligence
    ) -> TeamHealthScore:
        """
        Calculate overall team health (0-100 scale).

        Factors:
        - Engineering score (40%)
        - Trend (30%)
        - Risk level (20%)
        - Blocker status (10%)
        """

        logger.debug(
            "[CTO] Calculating team health score"
        )

        score = 0.0

        # Engineering score (0-100) → 40%
        github_component = (snapshot.github.engineering_score / 100) * 40

        score += github_component

        # Trend (30%)
        trend_component = 0

        if trend.status == "improving":
            trend_component = 30
        elif trend.status == "stable":
            trend_component = 25
        elif trend.status == "declining":
            trend_component = 15

        score += trend_component

        # Risk level (20%)
        risk_component = 0

        if intelligence.risk_level == "Low":
            risk_component = 20
        elif intelligence.risk_level == "Medium":
            risk_component = 10
        elif intelligence.risk_level == "High":
            risk_component = 5

        score += risk_component

        # Blocker status (10%)
        blocker_component = 10

        if intelligence.blockers:
            blocker_component = max(0, 10 - (len(intelligence.blockers) * 2))

        score += blocker_component

        # Determine grade and status
        if score >= 85:
            grade = "A"
            status = "Excellent"
        elif score >= 75:
            grade = "B"
            status = "Healthy"
        elif score >= 60:
            grade = "C"
            status = "Moderate"
        elif score >= 45:
            grade = "D"
            status = "Needs Attention"
        else:
            grade = "F"
            status = "Critical"

        # Trend
        if trend.score_change > 5:
            trend_status = "improving"
        elif trend.score_change < -5:
            trend_status = "declining"
        else:
            trend_status = "stable"

        health = TeamHealthScore(

            score=score,

            grade=grade,

            status=status,

            trend=trend_status,

            last_updated=datetime.now()

        )

        logger.debug(
            f"[CTO] Team health: {grade} ({score:.0f}) - {status}"
        )

        return health

    def _generate_executive_alerts(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        intelligence,
        health: TeamHealthScore
    ) -> list[ExecutiveAlert]:
        """
        Generate prioritized alerts for CTO action.

        Returns only actionable alerts, prioritized.
        """

        logger.debug(
            "[CTO] Generating executive alerts"
        )

        alerts = []

        # Critical: Team health critical
        if health.status == "Critical":

            alerts.append(
                ExecutiveAlert(
                    priority="critical",
                    title="🚨 Team Health Critical",
                    description="Overall team health has dropped below acceptable levels.",
                    affected_engineer=None,
                    suggested_action=(
                        "Schedule immediate 1:1s with team leads to identify root cause. "
                        "Review recent changes, deadlines, or team composition."
                    ),
                    metric="Team Health Score",
                    current_value=f"{health.score:.0f}",
                    threshold="45+",
                    created_at=datetime.now()
                )
            )

        # High: Velocity declining sharply
        if trend.status == "declining" and abs(trend.score_change) > 15:

            alerts.append(
                ExecutiveAlert(
                    priority="high",
                    title="⚠️ Velocity Declining",
                    description=(
                        f"Engineering score dropped {abs(trend.score_change):.0f} points. "
                        f"Commit activity is below trend."
                    ),
                    affected_engineer=None,
                    suggested_action=(
                        "Check if team is blocked on external dependencies. "
                        "Review recent project scope changes or resource constraints."
                    ),
                    metric="Engineering Score Change",
                    current_value=f"{trend.score_change:+.0f}",
                    threshold="Stable ≥ -5",
                    created_at=datetime.now()
                )
            )

        # High: Multiple blockers
        if intelligence.blockers and len(intelligence.blockers) >= 3:

            alerts.append(
                ExecutiveAlert(
                    priority="high",
                    title="🔴 Multiple Blockers Detected",
                    description=(
                        f"{len(intelligence.blockers)} blockers currently affecting the team."
                    ),
                    affected_engineer=None,
                    suggested_action=(
                        "Review blocker list. Prioritize removal of blocking items. "
                        "Consider assigning helpers or escalating dependencies."
                    ),
                    metric="Active Blockers",
                    current_value=str(len(intelligence.blockers)),
                    threshold="0-2",
                    created_at=datetime.now()
                )
            )

        # High: Risk level high
        if intelligence.risk_level == "High":

            alerts.append(
                ExecutiveAlert(
                    priority="high",
                    title="⚠️ High Risk Detected",
                    description="Multiple risk factors indicate team disengagement or burnout potential.",
                    affected_engineer=None,
                    suggested_action=(
                        "Conduct wellbeing check-in with team. "
                        "Review workload distribution and upcoming commitments."
                    ),
                    metric="Risk Level",
                    current_value="High",
                    threshold="Low",
                    created_at=datetime.now()
                )
            )

        # Medium: Attendance issues
        if not snapshot.attendance.present:

            alerts.append(
                ExecutiveAlert(
                    priority="medium",
                    title="📍 Low Attendance Recorded",
                    description="Attendance metrics below typical levels.",
                    affected_engineer=None,
                    suggested_action=(
                        "Check if team members are out, on vacation, or have scheduling issues. "
                        "Verify attendance system is working correctly."
                    ),
                    metric="Attendance Status",
                    current_value="Low",
                    threshold="Present",
                    created_at=datetime.now()
                )
            )

        logger.debug(
            f"[CTO] Generated {len(alerts)} alerts "
            f"(critical={len([a for a in alerts if a.priority == 'critical'])})"
        )

        return alerts

    def _generate_recommendations(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        intelligence,
        alerts: list[ExecutiveAlert]
    ) -> list[dict]:
        """
        Generate actionable recommendations for CTO.
        """

        logger.debug(
            "[CTO] Generating recommendations"
        )

        recommendations = []

        # If declining trend
        if trend.status == "declining":

            recommendations.append({
                "category": "Immediate Action",
                "title": "Address Velocity Decline",
                "description": (
                    "Engineering velocity is declining. "
                    "Review recent changes: deadlines, scope, team changes, blockers."
                ),
                "priority": "high",
                "estimated_impact": "Restore team momentum"
            })

        # If stable/improving
        if trend.status in ["stable", "improving"]:

            recommendations.append({
                "category": "Maintain",
                "title": "Current Pace is Healthy",
                "description": "Team is tracking well. Continue current cadence.",
                "priority": "info",
                "estimated_impact": "Sustain productivity"
            })

        # If blockers exist
        if intelligence.blockers:

            recommendations.append({
                "category": "Unblocking",
                "title": f"Resolve {len(intelligence.blockers)} Blocker(s)",
                "description": (
                    "Active blockers are limiting team progress. "
                    "Prioritize removal: assign helpers, escalate dependencies, remove obstacles."
                ),
                "priority": "high",
                "estimated_impact": f"Unblock ~{len(intelligence.blockers)} issue(s)"
            })

        # If risk is medium
        if intelligence.risk_level == "Medium":

            recommendations.append({
                "category": "Prevention",
                "title": "Monitor Team Engagement",
                "description": (
                    "Team is at moderate risk. "
                    "Conduct 1:1 check-ins, review workload, watch for burnout signals."
                ),
                "priority": "medium",
                "estimated_impact": "Prevent disengagement"
            })

        # If productivity moderate
        if intelligence.productivity == "Moderate":

            recommendations.append({
                "category": "Optimization",
                "title": "Improve Productivity Signals",
                "description": (
                    "Productivity is moderate. "
                    "Identify efficiency bottlenecks: meetings, interruptions, unclear priorities."
                ),
                "priority": "medium",
                "estimated_impact": "Increase velocity by ~15-20%"
            })

        logger.debug(
            f"[CTO] Generated {len(recommendations)} recommendations"
        )

        return recommendations

    def _extract_key_metrics(
        self,
        snapshot: EngineeringSnapshot,
        trend: TrendModel,
        intelligence
    ) -> dict:
        """
        Extract key metrics for CTO at-a-glance view.
        """

        return {
            "engineering_score": snapshot.github.engineering_score,
            "score_change": f"{trend.score_change:+.0f}",
            "commits": snapshot.github.commits,
            "pull_requests": snapshot.github.merged_prs,
            "open_issues": snapshot.github.open_issues,
            "productivity": intelligence.productivity,
            "risk_level": intelligence.risk_level,
            "active_blockers": len(intelligence.blockers),
            "trend": trend.status
        }

    def _get_historical_trends(
        self,
        historical_data: Optional[list] = None
    ) -> dict:
        """
        Get historical trends for comparison.
        """

        if not historical_data or len(historical_data) < 2:

            return {
                "week_over_week": "N/A",
                "month_over_month": "N/A",
                "trend_direction": "stable"
            }

        # Compare last 2 snapshots
        current = historical_data[-1].get("signals", {}).get("github", {})
        previous = historical_data[-2].get("signals", {}).get("github", {})

        current_score = current.get("engineering_score", 0)
        previous_score = previous.get("engineering_score", 0)

        wow_change = current_score - previous_score

        direction = "improving" if wow_change > 0 else ("declining" if wow_change < 0 else "stable")

        return {
            "week_over_week": f"{wow_change:+.0f}",
            "month_over_month": "Tracking",
            "trend_direction": direction
        }

    def _get_blocker_status(
        self,
        intelligence
    ) -> dict:
        """
        Get blocker status for quick view.
        """

        return {
            "total_active": len(intelligence.blockers),
            "blockers": intelligence.blockers if intelligence.blockers else [],
            "status": (
                "🟢 No blockers" if not intelligence.blockers
                else f"🟡 {len(intelligence.blockers)} active"
            )
        }

    def _get_quick_actions(
        self,
        alerts: list[ExecutiveAlert],
        recommendations: list[dict]
    ) -> list[dict]:
        """
        Get one-click quick actions for CTO.
        """

        actions = []

        # Critical actions
        for alert in [a for a in alerts if a.priority == "critical"]:

            actions.append({
                "title": f"Act: {alert.title}",
                "description": alert.suggested_action,
                "action_type": "immediate",
                "endpoint": f"/cto/action/alert/{alert.title}"
            })

        # High priority recommendations
        for rec in [r for r in recommendations if r.get("priority") == "high"]:

            actions.append({
                "title": f"Todo: {rec['title']}",
                "description": rec["description"],
                "action_type": "priority",
                "endpoint": f"/cto/action/recommendation"
            })

        return actions[:5]  # Top 5 actions
