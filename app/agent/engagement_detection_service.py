"""
Engagement Detection Service - Identifies disengagement patterns.

Detects:
- Late arrivals (2+ days)
- Below-trend commit activity
- Low check-in response rates
- Negative sentiment trends
- Likely burnout indicators
"""

from datetime import date, datetime, timedelta
from typing import Optional

from app.models.agent_models import EngagementSignal
from app.models.engineering_models import EngineeringSnapshot
from app.utils.logger import logger


class EngagementDetectionService:
    """
    Monitors engineer engagement patterns.

    Triggers proactive check-ins when disengagement detected.
    """

    def __init__(self):

        logger.debug(
            "EngagementDetectionService initialized"
        )

    def analyze_engagement(
        self,
        engineer: str,
        snapshot: EngineeringSnapshot,
        historical_snapshots: list[dict],
        attendance_7d: list[dict],
        check_in_data_7d: Optional[list[dict]] = None
    ) -> EngagementSignal:
        """
        Analyze 7-day engagement for an engineer.

        Computes:
        - Late arrivals (from attendance)
        - Commit trend (from GitHub)
        - Response rate (from check-ins)
        - Sentiment trend (from check-in tones)
        - Overall disengagement risk
        """

        logger.debug(
            f"[Engagement] Analyzing engagement for {engineer}"
        )

        # Late arrivals count
        late_arrivals = self._count_late_arrivals(
            attendance_7d
        )

        # Commit trend vs baseline
        commit_trend = self._calculate_commit_trend(
            snapshot,
            historical_snapshots
        )

        # Check-in response rate
        response_rate = self._calculate_response_rate(
            check_in_data_7d
        )

        # Sentiment from check-ins
        sentiment_trend = self._calculate_sentiment_trend(
            check_in_data_7d
        )

        # Disengagement risk assessment
        risk_level = self._assess_disengagement_risk(

            late_arrivals=late_arrivals,

            commit_trend=commit_trend,

            response_rate=response_rate,

            sentiment_trend=sentiment_trend

        )

        logger.debug(
            f"[Engagement] {engineer}: "
            f"late={late_arrivals}, trend={commit_trend:+.1f}%, "
            f"response={response_rate:.1%}, risk={risk_level}"
        )

        return EngagementSignal(

            engineer=engineer,

            date=date.today(),

            late_arrivals_7d=late_arrivals,

            commit_trend_7d=commit_trend,

            response_rate_7d=response_rate,

            sentiment_trend=sentiment_trend,

            disengagement_risk=risk_level

        )

    def _count_late_arrivals(
        self,
        attendance_7d: list[dict]
    ) -> int:
        """
        Count days in past 7 where arrival was late (after 10am threshold).
        """

        late_count = 0

        for record in attendance_7d:

            check_in_time = record.get("check_in_time")

            if check_in_time:

                # Parse time if string
                if isinstance(check_in_time, str):

                    try:

                        hour = int(check_in_time.split(":")[0])

                        if hour >= 10:  # 10am threshold

                            late_count += 1

                    except (ValueError, IndexError):
                        pass

        logger.debug(
            f"[Engagement] Late arrivals: {late_count}/7 days"
        )

        return late_count

    def _calculate_commit_trend(
        self,
        current: EngineeringSnapshot,
        historical: list[dict]
    ) -> float:
        """
        Calculate % change in commits vs 7-day average.
        """

        if not historical:

            logger.debug(
                "[Engagement] No historical data for trend"
            )

            return 0.0

        current_commits = current.github.commits

        historical_commits = [

            snap.get("signals", {}).get("github", {}).get("commits", 0)

            for snap in historical

        ]

        avg_historical = (
            sum(historical_commits) / len(historical_commits)
            if historical_commits
            else 1
        )

        if avg_historical == 0:

            return 0.0

        trend = (
            (current_commits - avg_historical) / avg_historical * 100
        )

        logger.debug(
            f"[Engagement] Commit trend: {current_commits} vs avg {avg_historical:.1f} = {trend:+.1f}%"
        )

        return trend

    def _calculate_response_rate(
        self,
        check_in_data: Optional[list[dict]]
    ) -> float:
        """
        Calculate % of check-ins responded to in past 7 days.
        """

        if not check_in_data:

            logger.debug(
                "[Engagement] No check-in data"
            )

            return 0.0

        responded = sum(
            1 for checkin in check_in_data
            if checkin.get("responded", False)
        )

        rate = responded / len(check_in_data) if check_in_data else 0.0

        logger.debug(
            f"[Engagement] Response rate: {responded}/{len(check_in_data)} = {rate:.1%}"
        )

        return rate

    def _calculate_sentiment_trend(
        self,
        check_in_data: Optional[list[dict]]
    ) -> str:
        """
        Determine overall sentiment trend from check-in tones.
        """

        if not check_in_data:

            return "neutral"

        tones = [
            checkin.get("tone", "neutral")
            for checkin in check_in_data
        ]

        positive = sum(1 for t in tones if t == "positive")
        negative = sum(1 for t in tones if t == "negative")

        if positive > len(tones) * 0.6:

            trend = "positive"

        elif negative > len(tones) * 0.4:

            trend = "negative"

        else:

            trend = "neutral"

        logger.debug(
            f"[Engagement] Sentiment: positive={positive}, negative={negative}, trend={trend}"
        )

        return trend

    def _assess_disengagement_risk(
        self,
        late_arrivals: int,
        commit_trend: float,
        response_rate: float,
        sentiment_trend: str
    ) -> str:
        """
        Assess overall disengagement risk from multiple signals.

        Returns: "low", "medium", or "high"
        """

        risk_score = 0

        # Late arrivals (2+ = risk)
        if late_arrivals >= 2:

            risk_score += 2

            logger.debug(
                f"[Engagement] +2 risk: {late_arrivals} late arrivals"
            )

        # Commit trend below -20% = concern
        if commit_trend < -20:

            risk_score += 2

            logger.debug(
                f"[Engagement] +2 risk: commits down {commit_trend:.1f}%"
            )

        # Low response rate < 50%
        if response_rate < 0.5:

            risk_score += 1

            logger.debug(
                f"[Engagement] +1 risk: response rate {response_rate:.1%}"
            )

        # Negative sentiment
        if sentiment_trend == "negative":

            risk_score += 2

            logger.debug(
                "[Engagement] +2 risk: negative sentiment"
            )

        # Determine level
        if risk_score >= 4:

            risk = "high"

        elif risk_score >= 2:

            risk = "medium"

        else:

            risk = "low"

        logger.debug(
            f"[Engagement] Risk assessment: score={risk_score} → {risk}"
        )

        return risk

    def should_trigger_disengagement_checkin(
        self,
        engagement: EngagementSignal
    ) -> bool:
        """
        Determine if proactive check-in should be sent.

        Conditions:
        - Medium or high risk
        - 2+ late arrivals + below-trend commits
        """

        if engagement.disengagement_risk == "high":

            logger.info(
                f"[Engagement] Trigger check-in for {engagement.engineer}: HIGH risk"
            )

            return True

        if engagement.disengagement_risk == "medium":

            # Additional check: late arrivals + commit decline
            if (
                engagement.late_arrivals_7d >= 2
                and engagement.commit_trend_7d < -15
            ):

                logger.info(
                    f"[Engagement] Trigger check-in for {engagement.engineer}: "
                    f"medium risk + pattern match"
                )

                return True

        return False

    def get_disengagement_reason(
        self,
        engagement: EngagementSignal
    ) -> str:
        """
        Generate human-readable reason for disengagement check-in.
        """

        reasons = []

        if engagement.late_arrivals_7d >= 2:

            reasons.append(
                f"few later arrivals lately ({engagement.late_arrivals_7d} days)"
            )

        if engagement.commit_trend_7d < -20:

            reasons.append(
                f"commits are trending down ({engagement.commit_trend_7d:+.1f}%)"
            )

        if engagement.response_rate_7d < 0.5:

            reasons.append(
                f"lower response rate on check-ins ({engagement.response_rate_7d:.1%})"
            )

        if engagement.sentiment_trend == "negative":

            reasons.append(
                "some negative signals in recent check-ins"
            )

        return " and ".join(reasons) or "subtle disengagement signals"
