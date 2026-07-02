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
    SentCheckin,
)
from app.models.agent_models import BlockerAlert, DailyIntent, DailyOutcome, IntentOutcomeMatch
from app.utils.logger import logger


class AgentStore:
    """
    Store for the agentic loop.

    The application default is database-backed. Passing a custom storage_dir
    preserves the original JSON behavior for isolated tests.
    """

    def __init__(self, storage_dir: str | Path = "storage/agent"):
        self.storage_dir = Path(storage_dir)
        self.use_database = str(self.storage_dir).replace("\\", "/") == "storage/agent"

        if self.use_database:
            init_db()
            return

        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.checkins_file = self.storage_dir / "checkins.json"
        self.outcomes_file = self.storage_dir / "outcomes.json"
        self.blockers_file = self.storage_dir / "blockers.json"
        self.matches_file = self.storage_dir / "intent_outcome_matches.json"
        self.sent_file = self.storage_dir / "sent_checkins.json"
        self.consent_file = self.storage_dir / "consent.json"

    def _load(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        with open(path, encoding="utf-8") as file:
            return json.load(file)

    def _save(self, path: Path, rows: list[dict[str, Any]]) -> None:
        temp_path = path.with_suffix(".tmp")
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(rows, file, indent=4)
        temp_path.replace(path)

    @staticmethod
    def _parse_datetime(value: str | None) -> datetime | None:
        return datetime.fromisoformat(value) if value else None

    @staticmethod
    def _in_range(row: dict[str, Any], start: date | None, end: date | None) -> bool:
        row_date = row.get("date")
        if not row_date:
            return True
        parsed = date.fromisoformat(row_date)
        if start and parsed < start:
            return False
        if end and parsed > end:
            return False
        return True

    @staticmethod
    def _sent_to_dict(row: SentCheckin) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "slack_id": row.slack_id,
            "date": row.date.isoformat(),
            "sent_at": row.sent_at.isoformat(),
            "success": row.success,
            "message_ts": row.message_ts,
            "responded": row.responded,
            "responded_at": row.responded_at.isoformat() if row.responded_at else None,
            "reminder_sent": row.reminder_sent,
            "reminded_at": row.reminded_at.isoformat() if row.reminded_at else None,
            "closed_no_response": row.closed_no_response,
            "closed_at": row.closed_at.isoformat() if row.closed_at else None,
        }

    @staticmethod
    def _intent_to_dict(row: DailyIntentRecord) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "date": row.date.isoformat(),
            "intent": row.intent,
            "blockers": row.blockers,
            "tone": row.tone,
            "responded_at": row.created_at.isoformat(),
        }

    @staticmethod
    def _outcome_to_dict(row: DailyOutcomeRecord) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "date": row.date.isoformat(),
            "outcome": row.outcome,
            "achieved_intent": row.achieved_intent,
            "additional_blockers": [],
            "sentiment": row.sentiment,
            "responded_at": row.created_at.isoformat(),
        }

    @staticmethod
    def _blocker_to_dict(row: BlockerRecord) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "blocker_text": row.blocker,
            "source": "check_in",
            "mentioned_at": row.mentioned_at.isoformat(),
            "flagged_at": row.created_at.isoformat(),
            "suggested_helper": row.suggested_helper,
            "helper_reason": "",
            "resolved": row.resolved,
            "resolved_at": None,
        }

    @staticmethod
    def _match_to_dict(row: IntentOutcomeMatchRecord) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "date": row.date.isoformat(),
            "intent": row.intent,
            "outcome": row.outcome,
            "matched": row.achieved,
            "match_score": row.match_score,
            "blockers_stated": [],
            "blockers_actual": [],
            "analysis": row.notes or "",
        }

    @staticmethod
    def _consent_to_dict(row: AgentConsentRecord) -> dict[str, Any]:
        return {
            "engineer": row.engineer,
            "slack_id": row.slack_id,
            "opted_in": row.opted_in,
            "updated_at": row.updated_at.isoformat(),
        }

    def record_checkin_sent(
        self,
        member: dict,
        result: dict,
        checkin_type: str = "daily"
    ) -> None:
        if checkin_type not in {
            "daily",
            "eod",
            "reminder",
            "disengagement"
        }:

            checkin_type = "daily"

        if self.use_database:
            with get_session() as session:
                session.add(SentCheckin(
                    engineer=member.get("name"),
                    slack_id=member.get("slack_id"),
                    date=date.today(),
                    sent_at=self._parse_datetime(result.get("sent_at")) or datetime.now(),
                    success=result.get("success", False),
                    message_ts=result.get("message_ts"),
                ))
            return

        rows = self._load(self.sent_file)
        rows.append({
            "engineer": member.get("name"),
            "slack_id": member.get("slack_id"),
            "checkin_type": checkin_type,
            "date": date.today().isoformat(),
            "sent_at": result.get("sent_at") or datetime.now().isoformat(),
            "success": result.get("success", False),
            "message_ts": result.get("message_ts"),
            "responded": False,
            "reminder_sent": False,
            "closed_no_response": False,
        })
        self._save(self.sent_file, rows)

    def record_daily_checkin_sent(self, member: dict, result: dict) -> None:
        self.record_checkin_sent(
            member=member,
            result=result,
            checkin_type="daily"
        )

    def record_eod_checkin_sent(self, member: dict, result: dict) -> None:
        self.record_checkin_sent(
            member=member,
            result=result,
            checkin_type="eod"
        )

    def mark_responded(self, engineer: str, checkin_date: date | None = None) -> None:
        if self.use_database:
            target_date = checkin_date or date.today()
            with get_session() as session:
                rows = session.scalars(
                    select(SentCheckin).where(SentCheckin.date == target_date)
                ).all()
                for row in rows:
                    if (row.engineer or "").lower() == engineer.lower():
                        row.responded = True
                        row.responded_at = datetime.now()
            return

        rows = self._load(self.sent_file)
        target_date = (checkin_date or date.today()).isoformat()
        for row in rows:
            if row.get("engineer", "").lower() == engineer.lower() and row.get("date") == target_date:
                row["responded"] = True
                row["responded_at"] = datetime.now().isoformat()
        self._save(self.sent_file, rows)

    def record_reminder_sent(self, engineer: str, checkin_date: date | None = None) -> None:
        if self.use_database:
            target_date = checkin_date or date.today()
            with get_session() as session:
                rows = session.scalars(
                    select(SentCheckin).where(SentCheckin.date == target_date)
                ).all()
                for row in rows:
                    if (row.engineer or "").lower() == engineer.lower():
                        row.reminder_sent = True
                        row.reminded_at = datetime.now()
            return

        rows = self._load(self.sent_file)
        target_date = (checkin_date or date.today()).isoformat()
        for row in rows:
            if row.get("engineer", "").lower() == engineer.lower() and row.get("date") == target_date:
                row["reminder_sent"] = True
                row["reminded_at"] = datetime.now().isoformat()
        self._save(self.sent_file, rows)

    def close_no_responses(self, checkin_date: date | None = None) -> list[dict]:
        if self.use_database:
            target_date = checkin_date or date.today()
            closed = []
            with get_session() as session:
                rows = session.scalars(
                    select(SentCheckin).where(SentCheckin.date == target_date)
                ).all()
                for row in rows:
                    if row.success and row.reminder_sent and not row.responded and not row.closed_no_response:
                        row.closed_no_response = True
                        row.closed_at = datetime.now()
                        closed.append(self._sent_to_dict(row))
            return closed

        rows = self._load(self.sent_file)
        target_date = (checkin_date or date.today()).isoformat()
        closed = []
        for row in rows:
            if (
                row.get("date") == target_date
                and row.get("success")
                and row.get("reminder_sent")
                and not row.get("responded")
                and not row.get("closed_no_response")
            ):
                row["closed_no_response"] = True
                row["closed_at"] = datetime.now().isoformat()
                closed.append(row)
        self._save(self.sent_file, rows)
        return closed

    def pending_reminders(self, checkin_date: date | None = None) -> list[dict]:
        if self.use_database:
            target_date = checkin_date or date.today()
            with get_session() as session:
                rows = session.scalars(
                    select(SentCheckin).where(SentCheckin.date == target_date)
                ).all()
                return [
                    self._sent_to_dict(row)
                    for row in rows
                    if row.success and not row.responded and not row.reminder_sent
                ]

        target_date = (checkin_date or date.today()).isoformat()
        return [
            row
            for row in self._load(self.sent_file)
            if (
                row.get("date") == target_date
                and row.get("success")
                and not row.get("responded")
                and not row.get("reminder_sent")
            )
        ]

    def save_intent(self, intent: DailyIntent) -> None:
        if self.use_database:
            with get_session() as session:
                session.add(DailyIntentRecord(
                    engineer=intent.engineer,
                    date=intent.date,
                    intent=intent.intent,
                    blockers=intent.blockers,
                    tone=intent.tone,
                ))
            self.mark_responded(intent.engineer, intent.date)
            logger.info(f"[AgentStore] Saved daily intent for {intent.engineer}")
            return

        rows = self._load(self.checkins_file)
        rows.append(intent.to_dict())
        self._save(self.checkins_file, rows)
        self.mark_responded(intent.engineer, intent.date)
        logger.info(f"[AgentStore] Saved daily intent for {intent.engineer}")

    def save_outcome(self, outcome: DailyOutcome) -> None:
        if self.use_database:
            with get_session() as session:
                session.add(DailyOutcomeRecord(
                    engineer=outcome.engineer,
                    date=outcome.date,
                    outcome=outcome.outcome,
                    achieved_intent=outcome.achieved_intent,
                    sentiment=outcome.sentiment,
                ))
            logger.info(f"[AgentStore] Saved daily outcome for {outcome.engineer}")
            return

        rows = self._load(self.outcomes_file)
        rows.append(outcome.to_dict())
        self._save(self.outcomes_file, rows)
        logger.info(f"[AgentStore] Saved daily outcome for {outcome.engineer}")

    def save_blocker(self, blocker: BlockerAlert) -> None:
        if self.use_database:
            with get_session() as session:
                session.add(BlockerRecord(
                    engineer=blocker.engineer,
                    blocker=blocker.blocker_text,
                    mentioned_at=blocker.mentioned_at,
                    severity="medium",
                    suggested_helper=blocker.suggested_helper,
                    resolved=blocker.resolved,
                ))
            logger.info(f"[AgentStore] Saved blocker alert for {blocker.engineer}")
            return

        rows = self._load(self.blockers_file)
        rows.append(blocker.to_dict())
        self._save(self.blockers_file, rows)
        logger.info(f"[AgentStore] Saved blocker alert for {blocker.engineer}")

    def save_match(self, match: IntentOutcomeMatch) -> None:
        if self.use_database:
            with get_session() as session:
                session.add(IntentOutcomeMatchRecord(
                    engineer=match.engineer,
                    date=match.date,
                    intent=match.intent,
                    outcome=match.outcome,
                    match_score=match.match_score,
                    achieved=match.matched,
                    notes=match.analysis,
                ))
            logger.info(f"[AgentStore] Saved intent/outcome match for {match.engineer}")
            return

        rows = self._load(self.matches_file)
        rows.append(match.to_dict())
        self._save(self.matches_file, rows)
        logger.info(f"[AgentStore] Saved intent/outcome match for {match.engineer}")

    def list_intents(self, start: date | None = None, end: date | None = None) -> list[dict]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(select(DailyIntentRecord).order_by(DailyIntentRecord.id)).all()
                return [
                    self._intent_to_dict(row)
                    for row in rows
                    if self._in_range(self._intent_to_dict(row), start, end)
                ]

        return [
            row
            for row in self._load(self.checkins_file)
            if self._in_range(row, start, end)
        ]

    def list_outcomes(self, start: date | None = None, end: date | None = None) -> list[dict]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(select(DailyOutcomeRecord).order_by(DailyOutcomeRecord.id)).all()
                return [
                    self._outcome_to_dict(row)
                    for row in rows
                    if self._in_range(self._outcome_to_dict(row), start, end)
                ]

        return [
            row
            for row in self._load(self.outcomes_file)
            if self._in_range(row, start, end)
        ]

    def list_blockers(self, start: date | None = None, end: date | None = None) -> list[dict]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(select(BlockerRecord).order_by(BlockerRecord.id)).all()
                return [
                    self._blocker_to_dict(row)
                    for row in rows
                    if (
                        (not start or row.mentioned_at.date() >= start)
                        and (not end or row.mentioned_at.date() <= end)
                    )
                ]

        rows = self._load(self.blockers_file)
        if not start and not end:
            return rows

        filtered = []
        for row in rows:
            mentioned_at = row.get("mentioned_at")
            if not mentioned_at:
                filtered.append(row)
                continue
            mentioned_date = datetime.fromisoformat(mentioned_at).date()
            if start and mentioned_date < start:
                continue
            if end and mentioned_date > end:
                continue
            filtered.append(row)
        return filtered

    def list_matches(self, start: date | None = None, end: date | None = None) -> list[dict]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(
                    select(IntentOutcomeMatchRecord).order_by(IntentOutcomeMatchRecord.id)
                ).all()
                return [
                    self._match_to_dict(row)
                    for row in rows
                    if self._in_range(self._match_to_dict(row), start, end)
                ]

        return [
            row
            for row in self._load(self.matches_file)
            if self._in_range(row, start, end)
        ]

    def latest_intent(self, engineer: str) -> dict | None:
        rows = [
            row
            for row in self.list_intents()
            if row.get("engineer", "").lower() == engineer.lower()
        ]
        return rows[-1] if rows else None

    def status_summary(self) -> dict:
        sent = self._list_sent_checkins() if self.use_database else self._load(self.sent_file)
        intents = self.list_intents()
        outcomes = self.list_outcomes()
        blockers = self.list_blockers()
        consent = self.list_consent()
        open_blockers = [
            blocker
            for blocker in blockers
            if not blocker.get("resolved")
        ]

        return {
            "sent_checkins": len(sent),
            "intent_responses": len(intents),
            "outcome_responses": len(outcomes),
            "blockers_total": len(blockers),
            "blockers_open": len(open_blockers),
            "pending_reminders": len(self.pending_reminders()),
            "closed_no_response": len([
                row
                for row in sent
                if row.get("closed_no_response")
            ]),
            "opted_in_engineers": len([
                row
                for row in consent
                if row.get("opted_in")
            ]),
        }

    def set_consent(self, engineer: str, slack_id: str | None, opted_in: bool) -> dict:
        if self.use_database:
            with get_session() as session:
                existing = session.scalars(
                    select(AgentConsentRecord).where(AgentConsentRecord.engineer == engineer)
                ).first()
                if existing is None:
                    existing = AgentConsentRecord(
                        engineer=engineer,
                        slack_id=slack_id,
                        opted_in=opted_in,
                        updated_at=datetime.now(),
                    )
                    session.add(existing)
                else:
                    existing.slack_id = slack_id or existing.slack_id
                    existing.opted_in = opted_in
                    existing.updated_at = datetime.now()
                session.flush()
                return self._consent_to_dict(existing)

        rows = self._load(self.consent_file)
        existing = None
        for row in rows:
            if row.get("engineer", "").lower() == engineer.lower():
                existing = row
                break

        if existing is None:
            existing = {"engineer": engineer}
            rows.append(existing)

        existing["slack_id"] = slack_id or existing.get("slack_id")
        existing["opted_in"] = opted_in
        existing["updated_at"] = datetime.now().isoformat()
        self._save(self.consent_file, rows)
        return existing

    def is_opted_in(self, engineer: str | None = None, slack_id: str | None = None) -> bool:
        for row in self.list_consent():
            engineer_match = (
                engineer
                and row.get("engineer", "").lower() == engineer.lower()
            )
            slack_match = (
                slack_id
                and row.get("slack_id") == slack_id
            )
            if (engineer_match or slack_match) and row.get("opted_in"):
                return True
        return False

    def list_consent(self) -> list[dict]:
        if self.use_database:
            with get_session() as session:
                rows = session.scalars(
                    select(AgentConsentRecord).order_by(AgentConsentRecord.engineer)
                ).all()
                return [
                    self._consent_to_dict(row)
                    for row in rows
                ]

        return self._load(self.consent_file)

    def _list_sent_checkins(self) -> list[dict]:
        with get_session() as session:
            rows = session.scalars(select(SentCheckin).order_by(SentCheckin.id)).all()
            return [
                self._sent_to_dict(row)
                for row in rows
            ]
