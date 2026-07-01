"""
Team Health Metrics Service - Holistic team performance aggregation.

Provides:
- Team-wide metrics aggregation
- Historical trend comparisons
- Benchmarking
- Predictive health indicators
- Burnout detection
- Velocity metrics
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from app.utils.logger import logger


@dataclass
class TeamHealthMetrics:
    """Aggregated team health metrics."""

    overall_health_score: float  # 0-100
    team_size: int
    average_satisfaction: Optional[float]  # Based on sentiment
    velocity: float  # Commits per day
    velocity_trend: str  # improving/stable/declining
    engagement_level: float  # 0-100
    disengaged_count: int
    blocked_engineers: int
    total_blockers: int
    burnout_risk_count: int
    average_response_time: float  # Hours to respond to check-ins
    last_updated: datetime


@dataclass
class TeamBenchmark:
    """Team performance benchmarks."""

    metric_name: str
    current_value: float
    target_value: float
    industry_average: float
    status: str  # exceeding/meeting/below
    trend: str  # improving/stable/declining
    gap_to_target: float  # Positive = below target


class TeamHealthMetricsService:
    """
    Aggregates team-level metrics for CTO visibility.

    Transforms individual engineer metrics into team insights:
    - Combined health scores
    - Velocity trends
    - Engagement patterns
    - Risk indicators
    - Burnout detection
    """

    def __init__(self):

        logger.debug(
            "TeamHealthMetricsService initialized"
        )

    def aggregate_team_metrics(
        self,
        engineer_signals: list,
        team_size: int
    ) -> TeamHealthMetrics:
        """
        Aggregate individual engineer signals into team metrics.

        Args:
            engineer_signals: List of engineer signal dictionaries
            team_size: Total team member count
        """

        logger.info(
            f"[Metrics] Aggregating team metrics for {team_size} engineers"
        )

        if not engineer_signals:

            logger.warning(
                "[Metrics] No engineer signals provided. Using defaults."
            )

            return self._get_default_metrics(team_size)

        # Calculate health scores
        health_scores = [s.get("health_score", 50) for s in engineer_signals]
        overall_health = sum(health_scores) / len(health_scores) if health_scores else 50

        # Calculate engagement
        engagement_scores = [s.get("engagement_score", 50) for s in engineer_signals]
        avg_engagement = sum(engagement_scores) / len(engagement_scores) if engagement_scores else 50

        # Count disengaged
        disengaged = sum(1 for s in engineer_signals if s.get("engagement_score", 100) < 40)

        # Count blocked
        blocked = sum(1 for s in engineer_signals if s.get("blocked", False))

        # Count total blockers
        total_blockers = sum(len(s.get("blockers", [])) for s in engineer_signals)

        # Count burnout risk
        burnout_risk = sum(1 for s in engineer_signals if s.get("burnout_risk", False))

        # Aggregate velocity
        commits = sum(s.get("commits", 0) for s in engineer_signals)
        velocity = commits / team_size if team_size > 0 else 0

        # Average sentiment (satisfaction proxy)
        sentiments = [s.get("sentiment_score", 0) for s in engineer_signals]
        avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0

        # Response time
        response_times = [s.get("response_time_hours", 24) for s in engineer_signals]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 24

        logger.debug(
            f"[Metrics] Team metrics calculated: "
            f"health={overall_health:.0f}, "
            f"engagement={avg_engagement:.0f}, "
            f"disengaged={disengaged}, "
            f"blocked={blocked}, "
            f"burnout_risk={burnout_risk}"
        )

        metrics = TeamHealthMetrics(

            overall_health_score=overall_health,

            team_size=team_size,

            average_satisfaction=avg_sentiment,

            velocity=velocity,

            velocity_trend=self._calculate_velocity_trend(velocity),

            engagement_level=avg_engagement,

            disengaged_count=disengaged,

            blocked_engineers=blocked,

            total_blockers=total_blockers,

            burnout_risk_count=burnout_risk,

            average_response_time=avg_response_time,

            last_updated=datetime.now()

        )

        return metrics

    def get_benchmarks(
        self,
        metrics: TeamHealthMetrics
    ) -> list[TeamBenchmark]:
        """
        Compare team metrics to industry benchmarks.

        Returns list of benchmarks with status.
        """

        logger.debug(
            "[Metrics] Generating team benchmarks"
        )

        # Industry standards
        benchmarks = []

        # Health Score Benchmark
        health_benchmark = TeamBenchmark(

            metric_name="Overall Health Score",

            current_value=metrics.overall_health_score,

            target_value=75.0,

            industry_average=70.0,

            status=self._status_from_value(
                metrics.overall_health_score,
                75.0,
                70.0
            ),

            trend="stable",  # Would calculate from history

            gap_to_target=75.0 - metrics.overall_health_score

        )

        benchmarks.append(health_benchmark)

        # Engagement Benchmark
        engagement_benchmark = TeamBenchmark(

            metric_name="Team Engagement",

            current_value=metrics.engagement_level,

            target_value=80.0,

            industry_average=72.0,

            status=self._status_from_value(
                metrics.engagement_level,
                80.0,
                72.0
            ),

            trend="stable",

            gap_to_target=80.0 - metrics.engagement_level

        )

        benchmarks.append(engagement_benchmark)

        # Disengagement Rate Benchmark
        disengagement_rate = (metrics.disengaged_count / metrics.team_size * 100) if metrics.team_size > 0 else 0

        disengagement_benchmark = TeamBenchmark(

            metric_name="Disengagement Rate (%)",

            current_value=disengagement_rate,

            target_value=10.0,

            industry_average=15.0,

            status="exceeding" if disengagement_rate < 10.0 else ("meeting" if disengagement_rate <= 15.0 else "below"),

            trend="stable",

            gap_to_target=disengagement_rate - 10.0

        )

        benchmarks.append(disengagement_benchmark)

        # Response Time Benchmark
        response_benchmark = TeamBenchmark(

            metric_name="Avg Response Time (hours)",

            current_value=metrics.average_response_time,

            target_value=4.0,

            industry_average=8.0,

            status="exceeding" if metrics.average_response_time < 4.0 else ("meeting" if metrics.average_response_time <= 8.0 else "below"),

            trend="stable",

            gap_to_target=metrics.average_response_time - 4.0

        )

        benchmarks.append(response_benchmark)

        # Blocker Resolution Benchmark
        if metrics.team_size > 0:

            blockers_per_engineer = metrics.total_blockers / metrics.team_size

            blocker_benchmark = TeamBenchmark(

                metric_name="Blockers per Engineer",

                current_value=blockers_per_engineer,

                target_value=0.5,

                industry_average=1.2,

                status="exceeding" if blockers_per_engineer < 0.5 else ("meeting" if blockers_per_engineer <= 1.2 else "below"),

                trend="stable",

                gap_to_target=blockers_per_engineer - 0.5

            )

            benchmarks.append(blocker_benchmark)

        logger.debug(
            f"[Metrics] Generated {len(benchmarks)} benchmarks"
        )

        return benchmarks

    def detect_burnout_risks(
        self,
        engineer_signals: list
    ) -> dict:
        """
        Detect potential burnout patterns in team.

        Returns list of engineers at risk with reasons.
        """

        logger.debug(
            "[Metrics] Detecting burnout risks"
        )

        at_risk = []

        for signal in engineer_signals:

            engineer_name = signal.get("engineer", "Unknown")

            risk_factors = []

            # Factor 1: Low engagement
            if signal.get("engagement_score", 100) < 40:

                risk_factors.append("Low engagement trend")

            # Factor 2: High blocker count
            if len(signal.get("blockers", [])) >= 3:

                risk_factors.append("Multiple active blockers")

            # Factor 3: Late arrivals
            if signal.get("late_arrivals_7d", 0) >= 3:

                risk_factors.append("Frequent late arrivals (3+ days)")

            # Factor 4: Declining sentiment
            if signal.get("sentiment_trend") == "declining":

                risk_factors.append("Negative sentiment trend")

            # Factor 5: Non-responsive
            if signal.get("response_rate", 100) < 50:

                risk_factors.append("Low check-in response rate")

            # Factor 6: No commits
            if signal.get("commits", 0) == 0:

                risk_factors.append("No commits in past 7 days")

            if len(risk_factors) >= 2:

                at_risk.append({

                    "engineer": engineer_name,

                    "risk_level": "high" if len(risk_factors) >= 4 else "medium",

                    "risk_factors": risk_factors,

                    "recommended_action": self._get_burnout_action(risk_factors)

                })

        logger.debug(
            f"[Metrics] Identified {len(at_risk)} engineers at burnout risk"
        )

        return {"at_risk_engineers": at_risk}

    def get_velocity_projection(
        self,
        historical_metrics: list[TeamHealthMetrics],
        days_forward: int = 7
    ) -> dict:
        """
        Project team velocity trends forward.

        Returns projection for next N days.
        """

        logger.debug(
            f"[Metrics] Projecting velocity {days_forward} days forward"
        )

        if not historical_metrics or len(historical_metrics) < 2:

            logger.warning(
                "[Metrics] Insufficient historical data for projection"
            )

            return {
                "projection": "N/A",
                "confidence": 0.0,
                "message": "Need at least 2 historical snapshots"
            }

        # Simple linear trend
        recent = historical_metrics[-1].velocity
        previous = historical_metrics[-2].velocity

        trend = recent - previous

        projected_velocity = recent + (trend * days_forward)

        confidence = 0.6  # Low confidence with limited data

        return {

            "current_velocity": recent,

            "projected_velocity": max(0, projected_velocity),

            "trend_direction": "improving" if trend > 0 else ("declining" if trend < 0 else "stable"),

            "days_forward": days_forward,

            "confidence": confidence,

            "message": f"Team velocity {('increasing' if trend > 0 else 'decreasing' if trend < 0 else 'stable')}. "
                       f"Projected {max(0, projected_velocity):.1f} commits/day in {days_forward} days."

        }

    def _get_default_metrics(self, team_size: int) -> TeamHealthMetrics:
        """Get default metrics when no signals available."""

        return TeamHealthMetrics(

            overall_health_score=50.0,

            team_size=team_size,

            average_satisfaction=None,

            velocity=0.0,

            velocity_trend="stable",

            engagement_level=50.0,

            disengaged_count=0,

            blocked_engineers=0,

            total_blockers=0,

            burnout_risk_count=0,

            average_response_time=24.0,

            last_updated=datetime.now()

        )

    def _calculate_velocity_trend(self, velocity: float) -> str:
        """Determine velocity trend. Would compare to historical average."""

        # Simplified: assume baseline of 5 commits/day
        if velocity > 6:
            return "improving"
        elif velocity < 4:
            return "declining"
        else:
            return "stable"

    def _status_from_value(
        self,
        current: float,
        target: float,
        industry_avg: float
    ) -> str:
        """Determine status relative to target."""

        if current >= target:
            return "exceeding"
        elif current >= industry_avg:
            return "meeting"
        else:
            return "below"

    def _get_burnout_action(self, risk_factors: list) -> str:
        """Get recommended action based on risk factors."""

        if "Multiple active blockers" in risk_factors:
            return "Schedule 1:1 to unblock. Consider reassigning tasks."

        if "Low engagement trend" in risk_factors:
            return "Conduct wellbeing check-in. Discuss workload and career goals."

        if "No commits in past 7 days" in risk_factors:
            return "Verify engineer is working. Check for hidden blockers or personal issues."

        return "Monitor closely. Conduct supportive check-in. Consider workload redistribution."
