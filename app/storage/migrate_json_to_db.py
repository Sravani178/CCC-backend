from __future__ import annotations

from datetime import date, datetime
import json
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.database.db import get_session, init_db
from app.database.models import (
    AgentConsentRecord,
    BlockerRecord,
    DailyIntentRecord,
    DailyOutcomeRecord,
    IntentOutcomeMatchRecord,
    MetricSnapshot,
    SentCheckin,
)


def _load_rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def _parse_date(value: str | None) -> date:
    return date.fromisoformat(value) if value else date.today()


def _parse_datetime(value: str | None) -> datetime:
    return datetime.fromisoformat(value) if value else datetime.now()


def migrate_json_to_db(
    agent_dir: str | Path = "storage/agent",
    metrics_dir: str | Path = "storage/metrics"
) -> dict[str, int]:
    """
    One-time migration for existing JSON development data.

    The migration is conservative: if a target table already has rows, that
    table is skipped to avoid duplicate demo data.
    """

    init_db()
    agent_path = Path(agent_dir)
    metrics_path = Path(metrics_dir)
    imported = {
        "sent_checkins": 0,
        "daily_intents": 0,
        "daily_outcomes": 0,
        "blockers": 0,
        "intent_outcome_matches": 0,
        "agent_consent": 0,
        "metric_snapshots": 0,
    }

    with get_session() as session:
        if not session.scalars(select(SentCheckin).limit(1)).first():
            for row in _load_rows(agent_path / "sent_checkins.json"):
                session.add(SentCheckin(
                    engineer=row.get("engineer"),
                    slack_id=row.get("slack_id"),
                    date=_parse_date(row.get("date")),
                    sent_at=_parse_datetime(row.get("sent_at")),
                    success=row.get("success", False),
                    message_ts=row.get("message_ts"),
                    responded=row.get("responded", False),
                    responded_at=_parse_datetime(row.get("responded_at")) if row.get("responded_at") else None,
                    reminder_sent=row.get("reminder_sent", False),
                    reminded_at=_parse_datetime(row.get("reminded_at")) if row.get("reminded_at") else None,
                    closed_no_response=row.get("closed_no_response", False),
                    closed_at=_parse_datetime(row.get("closed_at")) if row.get("closed_at") else None,
                ))
                imported["sent_checkins"] += 1

        if not session.scalars(select(DailyIntentRecord).limit(1)).first():
            for row in _load_rows(agent_path / "checkins.json"):
                session.add(DailyIntentRecord(
                    engineer=row.get("engineer", "unknown"),
                    date=_parse_date(row.get("date")),
                    intent=row.get("intent", ""),
                    blockers=row.get("blockers", []),
                    tone=row.get("tone", "neutral"),
                ))
                imported["daily_intents"] += 1

        if not session.scalars(select(DailyOutcomeRecord).limit(1)).first():
            for row in _load_rows(agent_path / "outcomes.json"):
                session.add(DailyOutcomeRecord(
                    engineer=row.get("engineer", "unknown"),
                    date=_parse_date(row.get("date")),
                    outcome=row.get("outcome", ""),
                    achieved_intent=row.get("achieved_intent", False),
                    sentiment=row.get("sentiment", "neutral"),
                ))
                imported["daily_outcomes"] += 1

        if not session.scalars(select(BlockerRecord).limit(1)).first():
            for row in _load_rows(agent_path / "blockers.json"):
                session.add(BlockerRecord(
                    engineer=row.get("engineer", "unknown"),
                    blocker=row.get("blocker_text", ""),
                    mentioned_at=_parse_datetime(row.get("mentioned_at")),
                    severity="medium",
                    suggested_helper=row.get("suggested_helper"),
                    resolved=row.get("resolved", False),
                ))
                imported["blockers"] += 1

        if not session.scalars(select(IntentOutcomeMatchRecord).limit(1)).first():
            for row in _load_rows(agent_path / "intent_outcome_matches.json"):
                session.add(IntentOutcomeMatchRecord(
                    engineer=row.get("engineer", "unknown"),
                    date=_parse_date(row.get("date")),
                    intent=row.get("intent", ""),
                    outcome=row.get("outcome", ""),
                    match_score=row.get("match_score", 0.0),
                    achieved=row.get("matched", False),
                    notes=row.get("analysis", ""),
                ))
                imported["intent_outcome_matches"] += 1

        if not session.scalars(select(AgentConsentRecord).limit(1)).first():
            for row in _load_rows(agent_path / "consent.json"):
                session.add(AgentConsentRecord(
                    engineer=row.get("engineer", "unknown"),
                    slack_id=row.get("slack_id"),
                    opted_in=row.get("opted_in", False),
                    updated_at=_parse_datetime(row.get("updated_at")),
                ))
                imported["agent_consent"] += 1

        if not session.scalars(select(MetricSnapshot).limit(1)).first():
            for path in sorted(metrics_path.glob("*.json")):
                with open(path, encoding="utf-8") as file:
                    payload = json.load(file)
                repository = payload.get("repository", {})
                session.add(MetricSnapshot(
                    timestamp=_parse_datetime(payload.get("timestamp")),
                    owner=repository.get("owner", "unknown"),
                    repo=repository.get("name", "unknown"),
                    payload=payload,
                ))
                imported["metric_snapshots"] += 1

    return imported


if __name__ == "__main__":
    print(migrate_json_to_db())
