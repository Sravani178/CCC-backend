"""
Data models for the Agentic LLM system.

Handles:
- Daily intentions from check-ins
- Daily outcomes
- Engagement signals
- Blocker alerts
- Weekly digest data
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional


@dataclass
class DailyIntent:
    """
    Engineer's stated daily intention from morning check-in.
    """

    engineer: str
    date: date
    intent: str
    blockers: list[str] = field(default_factory=list)
    tone: str = "neutral"  # positive, neutral, negative
    responded_at: Optional[datetime] = None
    raw_response: str = ""

    def to_dict(self) -> dict:
        return {
            "engineer": self.engineer,
            "date": self.date.isoformat(),
            "intent": self.intent,
            "blockers": self.blockers,
            "tone": self.tone,
            "responded_at": self.responded_at.isoformat() if self.responded_at else None,
        }


@dataclass
class DailyOutcome:
    """
    Engineer's actual daily outcome from end-of-day check-in.
    """

    engineer: str
    date: date
    outcome: str
    achieved_intent: bool
    additional_blockers: list[str] = field(default_factory=list)
    sentiment: str = "neutral"  # positive, neutral, negative
    responded_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "engineer": self.engineer,
            "date": self.date.isoformat(),
            "outcome": self.outcome,
            "achieved_intent": self.achieved_intent,
            "additional_blockers": self.additional_blockers,
            "sentiment": self.sentiment,
            "responded_at": self.responded_at.isoformat() if self.responded_at else None,
        }


@dataclass
class EngagementSignal:
    """
    Rolling engagement metrics for an engineer.
    Used to detect disengagement patterns.
    """

    engineer: str
    date: date
    late_arrivals_7d: int
    commit_trend_7d: float  # % change from baseline
    response_rate_7d: float  # 0.0 to 1.0
    sentiment_trend: str  # positive, neutral, negative
    disengagement_risk: str = "low"  # low, medium, high

    def to_dict(self) -> dict:
        return {
            "engineer": self.engineer,
            "date": self.date.isoformat(),
            "late_arrivals_7d": self.late_arrivals_7d,
            "commit_trend_7d": self.commit_trend_7d,
            "response_rate_7d": self.response_rate_7d,
            "sentiment_trend": self.sentiment_trend,
            "disengagement_risk": self.disengagement_risk,
        }


@dataclass
class BlockerAlert:
    """
    Alert for a blocker mentioned by an engineer.
    Escalates to CTO dashboard for action.
    """

    engineer: str
    blocker_text: str
    source: str = "check_in"  # check_in, manual, github_issue
    mentioned_at: datetime = field(default_factory=datetime.now)
    flagged_at: Optional[datetime] = None
    suggested_helper: Optional[str] = None
    helper_reason: str = ""
    resolved: bool = False
    resolved_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "engineer": self.engineer,
            "blocker_text": self.blocker_text,
            "source": self.source,
            "mentioned_at": self.mentioned_at.isoformat(),
            "flagged_at": self.flagged_at.isoformat() if self.flagged_at else None,
            "suggested_helper": self.suggested_helper,
            "helper_reason": self.helper_reason,
            "resolved": self.resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


@dataclass
class WeeklyDigest:
    """
    Weekly synthesis of team productivity and health.
    Compiled every Friday for CTO review.
    """

    week_start: date
    week_end: date
    attendance_trend: str  # improving, stable, declining
    velocity_trend: str  # improving, stable, declining
    blockers_raised: int
    blockers_resolved: int
    disengaged_engineers: list[str] = field(default_factory=list)
    sentiment_trend: str = "neutral"  # positive, neutral, negative
    team_observations: list[str] = field(default_factory=list)
    ai_summary: str = ""
    generated_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "week_start": self.week_start.isoformat(),
            "week_end": self.week_end.isoformat(),
            "attendance_trend": self.attendance_trend,
            "velocity_trend": self.velocity_trend,
            "blockers_raised": self.blockers_raised,
            "blockers_resolved": self.blockers_resolved,
            "disengaged_engineers": self.disengaged_engineers,
            "sentiment_trend": self.sentiment_trend,
            "team_observations": self.team_observations,
            "ai_summary": self.ai_summary,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
        }


@dataclass
class IntentOutcomeMatch:
    """
    Comparison between stated intent and actual outcome.
    Key metric for productivity assessment.
    """

    engineer: str
    date: date
    intent: str
    outcome: str
    matched: bool
    match_score: float  # 0.0 to 1.0
    blockers_stated: list[str] = field(default_factory=list)
    blockers_actual: list[str] = field(default_factory=list)
    analysis: str = ""

    def to_dict(self) -> dict:
        return {
            "engineer": self.engineer,
            "date": self.date.isoformat(),
            "intent": self.intent,
            "outcome": self.outcome,
            "matched": self.matched,
            "match_score": self.match_score,
            "blockers_stated": self.blockers_stated,
            "blockers_actual": self.blockers_actual,
            "analysis": self.analysis,
        }
