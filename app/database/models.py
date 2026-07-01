from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.db import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        nullable=False
    )


class DashboardCacheRecord(TimestampMixin, Base):
    __tablename__ = "dashboard_cache"
    __table_args__ = (
        Index("ix_dashboard_cache_latest_cached_at", "is_latest", "cached_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cached_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_latest: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)


class MetricSnapshot(TimestampMixin, Base):
    __tablename__ = "metric_snapshots"
    __table_args__ = (
        Index("ix_metric_snapshots_repo_timestamp", "owner", "repo", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    owner: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    repo: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class SentCheckin(TimestampMixin, Base):
    __tablename__ = "sent_checkins"
    __table_args__ = (
        Index("ix_sent_checkins_engineer_date", "engineer", "date"),
        Index("ix_sent_checkins_pending", "date", "success", "responded", "reminder_sent"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str | None] = mapped_column(String(255), index=True)
    slack_id: Mapped[str | None] = mapped_column(String(255), index=True)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    message_ts: Mapped[str | None] = mapped_column(String(255))
    responded: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime)
    closed_no_response: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime)


class DailyIntentRecord(TimestampMixin, Base):
    __tablename__ = "daily_intents"
    __table_args__ = (
        Index("ix_daily_intents_engineer_date", "engineer", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    intent: Mapped[str] = mapped_column(Text, nullable=False)
    blockers: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tone: Mapped[str] = mapped_column(String(100), nullable=False)


class DailyOutcomeRecord(TimestampMixin, Base):
    __tablename__ = "daily_outcomes"
    __table_args__ = (
        Index("ix_daily_outcomes_engineer_date", "engineer", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    achieved_intent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(100), nullable=False)


class BlockerRecord(TimestampMixin, Base):
    __tablename__ = "blockers"
    __table_args__ = (
        Index("ix_blockers_engineer_mentioned_at", "engineer", "mentioned_at"),
        Index("ix_blockers_resolved_mentioned_at", "resolved", "mentioned_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    blocker: Mapped[str] = mapped_column(Text, nullable=False)
    mentioned_at: Mapped[datetime] = mapped_column(DateTime, index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(100), nullable=False)
    suggested_helper: Mapped[str | None] = mapped_column(String(255))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class IntentOutcomeMatchRecord(TimestampMixin, Base):
    __tablename__ = "intent_outcome_matches"
    __table_args__ = (
        Index("ix_intent_outcome_matches_engineer_date", "engineer", "date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    intent: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    match_score: Mapped[float] = mapped_column(nullable=False)
    achieved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class AgentConsentRecord(TimestampMixin, Base):
    __tablename__ = "agent_consent"
    __table_args__ = (
        UniqueConstraint("engineer", name="uq_agent_consent_engineer"),
        Index("ix_agent_consent_slack_opted_in", "slack_id", "opted_in"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    engineer: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    slack_id: Mapped[str | None] = mapped_column(String(255), index=True)
    opted_in: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
