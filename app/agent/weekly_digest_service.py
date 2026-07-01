"""
Weekly Digest Generator - Compiles Friday digest for CTO.

Synthesizes:
- Attendance trends
- Velocity changes  
- Blockers raised/resolved
- Sentiment trends
- Disengagement flags
- Team observations
- AI-assisted summary
"""

from datetime import date, datetime, timedelta
from typing import Optional

from app.models.agent_models import WeeklyDigest
from app.utils.logger import logger


class WeeklyDigestGenerator:
    """
    Generates comprehensive weekly engineering digest.

    Runs every Friday to give CTO:
    - Trend summary (improving/stable/declining)
    - Metrics this week vs last week
    - Blockers and resolutions
    - Team sentiment and engagement
    - Recommended actions
    """

    def __init__(self):

        logger.debug(
            "WeeklyDigestGenerator initialized"
        )

    def generate_digest(
        self,
        week_start: date,
        week_end: date,
        team_snapshots: list[dict],
        attendance_data: list[dict],
        blocker_data: list[dict],
        engagement_data: list[dict],
        ai_summary: str = ""
    ) -> WeeklyDigest:
        """
        Generate complete weekly digest.
        """

        logger.info(
            f"[Digest] Generating digest for week {week_start} to {week_end}"
        )

        # Analyze trends
        attendance_trend = self._analyze_attendance_trend(
            attendance_data
        )

        velocity_trend = self._analyze_velocity_trend(
            team_snapshots
        )

        # Blockers
        blockers_raised = sum(
            1 for b in blocker_data
            if not b.get("resolved", False)
        )

        blockers_resolved = sum(
            1 for b in blocker_data
            if b.get("resolved", False)
        )

        # Engagement
        sentiment_trend = self._analyze_sentiment_trend(
            engagement_data
        )

        disengaged = self._identify_disengaged(
            engagement_data
        )

        # Generate observations
        observations = self._generate_observations(

            attendance_trend=attendance_trend,

            velocity_trend=velocity_trend,

            blockers_raised=blockers_raised,

            blockers_resolved=blockers_resolved,

            sentiment=sentiment_trend,

            disengaged_count=len(disengaged)

        )

        logger.debug(
            f"[Digest] Generated {len(observations)} observations"
        )

        # Compile digest
        digest = WeeklyDigest(

            week_start=week_start,

            week_end=week_end,

            attendance_trend=attendance_trend,

            velocity_trend=velocity_trend,

            blockers_raised=blockers_raised,

            blockers_resolved=blockers_resolved,

            disengaged_engineers=disengaged,

            sentiment_trend=sentiment_trend,

            team_observations=observations,

            ai_summary=ai_summary,

            generated_at=datetime.now()

        )

        logger.info(
            f"[Digest] Digest generated: "
            f"attendance={attendance_trend}, "
            f"velocity={velocity_trend}, "
            f"blockers={blockers_raised} open, "
            f"disengaged={len(disengaged)}"
        )

        return digest

    def _analyze_attendance_trend(
        self,
        attendance_data: list[dict]
    ) -> str:
        """
        Analyze attendance trend: improving, stable, declining.
        """

        if not attendance_data:

            logger.debug(
                "[Digest] No attendance data"
            )

            return "stable"

        # Simple: count present/absent ratio
        present_count = sum(
            1 for a in attendance_data
            if str(a.get("status", "")).strip().lower() == "present"
        )

        total = len(attendance_data)

        present_rate = present_count / total if total > 0 else 0.5

        if present_rate > 0.8:

            trend = "improving"

        elif present_rate < 0.6:

            trend = "declining"

        else:

            trend = "stable"

        logger.debug(
            f"[Digest] Attendance trend: {present_rate:.1%} present → {trend}"
        )

        return trend

    def _analyze_velocity_trend(
        self,
        snapshots: list[dict]
    ) -> str:
        """
        Analyze code velocity trend from snapshots.
        """

        if len(snapshots) < 2:

            logger.debug(
                "[Digest] Insufficient snapshot data for velocity"
            )

            return "stable"

        # Compare recent commits vs baseline
        recent_commits = sum(
            s.get("signals", {}).get("github", {}).get("commits", 0)
            for s in snapshots[-3:]
        )

        baseline_commits = sum(
            s.get("signals", {}).get("github", {}).get("commits", 0)
            for s in snapshots[:-3] if len(snapshots) > 3
        ) or recent_commits

        avg_baseline = baseline_commits / 3 if baseline_commits > 0 else 1

        avg_recent = recent_commits / 3

        change = ((avg_recent - avg_baseline) / avg_baseline * 100
                  if avg_baseline > 0
                  else 0)

        if change > 15:

            trend = "improving"

        elif change < -15:

            trend = "declining"

        else:

            trend = "stable"

        logger.debug(
            f"[Digest] Velocity trend: baseline={avg_baseline:.1f}, "
            f"recent={avg_recent:.1f}, change={change:+.1f}% → {trend}"
        )

        return trend

    def _analyze_sentiment_trend(
        self,
        engagement_data: list[dict]
    ) -> str:
        """
        Analyze team sentiment from engagement data.
        """

        if not engagement_data:

            return "neutral"

        sentiments = [
            e.get("sentiment_trend", "neutral")
            for e in engagement_data
        ]

        positive = sum(
            1 for s in sentiments
            if s == "positive"
        )

        negative = sum(
            1 for s in sentiments
            if s == "negative"
        )

        if positive > len(sentiments) * 0.5:

            trend = "positive"

        elif negative > len(sentiments) * 0.4:

            trend = "negative"

        else:

            trend = "neutral"

        logger.debug(
            f"[Digest] Sentiment: positive={positive}, "
            f"negative={negative} → {trend}"
        )

        return trend

    def _identify_disengaged(
        self,
        engagement_data: list[dict]
    ) -> list[str]:
        """
        Identify engineers showing disengagement signals.
        """

        disengaged = [

            e.get("engineer")

            for e in engagement_data

            if e.get("disengagement_risk") in ["medium", "high"]

        ]

        logger.debug(
            f"[Digest] {len(disengaged)} disengaged engineers identified"
        )

        return disengaged

    def _generate_observations(
        self,
        attendance_trend: str,
        velocity_trend: str,
        blockers_raised: int,
        blockers_resolved: int,
        sentiment: str,
        disengaged_count: int
    ) -> list[str]:
        """
        Generate human-readable observations for the digest.
        """

        observations = []

        # Attendance
        if attendance_trend == "improving":

            observations.append(
                "✅ Attendance is improving - team is back on track."
            )

        elif attendance_trend == "declining":

            observations.append(
                "⚠️ Attendance declining - may indicate disengagement or issues."
            )

        else:

            observations.append(
                "→ Attendance is steady this week."
            )

        # Velocity
        if velocity_trend == "improving":

            observations.append(
                "✅ Code velocity is up - strong shipping pace."
            )

        elif velocity_trend == "declining":

            observations.append(
                "⚠️ Code velocity down - may indicate blockers or scope creep."
            )

        else:

            observations.append(
                "→ Code velocity is consistent week-over-week."
            )

        # Blockers
        if blockers_resolved > 0:

            resolution_rate = (
                blockers_resolved / (blockers_resolved + blockers_raised) * 100
                if (blockers_resolved + blockers_raised) > 0
                else 0
            )

            observations.append(
                f"🔧 {blockers_resolved} blockers resolved this week "
                f"({resolution_rate:.0f}% resolution rate)."
            )

        if blockers_raised > 0:

            observations.append(
                f"⚠️ {blockers_raised} open blockers - "
                f"consider pairing or escalating."
            )

        # Sentiment
        if sentiment == "positive":

            observations.append(
                "😊 Team sentiment is positive - good vibes."
            )

        elif sentiment == "negative":

            observations.append(
                "😞 Negative sentiment detected - check in with team."
            )

        # Disengagement
        if disengaged_count > 0:

            observations.append(
                f"🚨 {disengaged_count} engineer(s) showing "
                f"disengagement signals - follow up recommended."
            )

        logger.debug(
            f"[Digest] Generated {len(observations)} observations"
        )

        return observations
