"""
Agent Scheduler - Orchestrates the proactive agentic loop.

Responsibilities:
- Schedule and run daily check-ins (~10am)
- Run end-of-day check-ins (optional)
- Detect and escalate blockers
- Monitor engagement and trigger support
- Compile and send weekly digest (Friday)
- Coordinate all agent services

Note: In production, use APScheduler or Celery for actual scheduling.
This service handles the orchestration logic.
"""

from datetime import date, datetime, timedelta
from difflib import SequenceMatcher

from app.agent.slack_agent_service import SlackAgentService
from app.agent.engagement_detection_service import EngagementDetectionService
from app.agent.blocker_escalation_service import BlockerEscalationService
from app.agent.weekly_digest_service import WeeklyDigestGenerator
from app.attendance.attendance_service import AttendanceService
from app.config import REQUIRE_AGENT_OPT_IN
from app.models.agent_models import IntentOutcomeMatch
from app.storage.agent_store import AgentStore
from app.storage.history_store import HistoryStore
from app.utils.logger import logger


class AgentSchedulerService:
    """
    Master orchestrator for the agentic loop.

    Daily Tasks:
    - 10am: Send check-in DMs
    - Parse responses as they come in
    - Detect and escalate blockers immediately
    - Monitor for disengagement

    Weekly Tasks:
    - Friday: Compile digest
    - Send to CTO

    All actions are logged for history and audit.
    """

    def __init__(self):

        self.slack_agent = SlackAgentService()

        self.engagement_detector = EngagementDetectionService()

        self.blocker_escalator = BlockerEscalationService()

        self.digest_generator = WeeklyDigestGenerator()

        self.store = AgentStore()

        logger.info(
            "AgentSchedulerService initialized"
        )

    # ===== DAILY TASKS =====

    def run_daily_checkins(
        self,
        team_members: list[dict]
    ) -> list[dict]:
        """
        Run at ~10am each day.

        Sends check-in DM to each team member.
        Format: {"slack_id": "...", "name": "..."}
        """

        logger.info(
            f"[Scheduler] Starting daily check-ins for {len(team_members)} team members"
        )

        team_members = self._filter_opted_in_members(
            team_members
        )

        results = []

        for member in team_members:

            result = self.slack_agent.send_daily_checkin(

                engineer_slack_id=member.get("slack_id"),

                engineer_name=member.get("name")

            )

            self.store.record_daily_checkin_sent(
                member,
                result
            )

            results.append(result)

        logger.info(
            f"[Scheduler] Daily check-ins sent to {len([r for r in results if r['success']])} team members"
        )

        return results

    def process_checkin_response(
        self,
        engineer: str,
        response_text: str
    ) -> dict:
        """
        Process incoming check-in response.

        Steps:
        1. Parse intent and blockers
        2. Detect blocker if present
        3. Create alert if needed
        4. Flag CTO dashboard if blocker
        """

        logger.info(
            f"[Scheduler] Processing check-in from {engineer}"
        )

        # Parse response
        intent = self.slack_agent.parse_intent_response(

            engineer=engineer,

            response_text=response_text

        )

        self.store.save_intent(
            intent
        )

        result = {

            "engineer": engineer,

            "intent": intent.to_dict(),

            "blocker_detected": False,

            "blocker_alert": None,

            "dashboard_flagged": False

        }

        # Extract blocker if present
        if intent.blockers:

            blocker_alert = self.blocker_escalator.detect_blocker(

                engineer=engineer,

                response_text=response_text

            )

            if blocker_alert:

                result["blocker_detected"] = True

                result["blocker_alert"] = blocker_alert.to_dict()

                self.store.save_blocker(
                    blocker_alert
                )

                # Flag CTO dashboard immediately
                dashboard_item = self.blocker_escalator.flag_cto_dashboard(
                    blocker_alert
                )

                result["dashboard_flagged"] = True

                logger.info(
                    f"[Scheduler] Blocker escalated for {engineer}"
                )

        logger.debug(
            f"[Scheduler] Check-in processed: "
            f"intent={intent.intent[:50]}..., "
            f"blockers={len(intent.blockers)}"
        )

        return result

    def run_eod_checkins(
        self,
        team_members: list[dict]
    ) -> list[dict]:
        """
        Send end-of-day check-ins using each engineer's latest stated intent.
        """

        logger.info(
            f"[Scheduler] Starting EOD check-ins for {len(team_members)} team members"
        )

        team_members = self._filter_opted_in_members(
            team_members
        )

        results = []

        for member in team_members:

            engineer = member.get("name")

            latest_intent = self.store.latest_intent(
                engineer
            ) if engineer else None

            result = self.slack_agent.send_eod_checkin(

                engineer_slack_id=member.get("slack_id"),

                engineer_name=engineer,

                stated_intent=latest_intent.get("intent") if latest_intent else None

            )

            self.store.record_eod_checkin_sent(
                member,
                result
            )

            results.append(result)

        return results

    def process_outcome_response(
        self,
        engineer: str,
        response_text: str
    ) -> dict:
        """
        Process an end-of-day response and compare it to the latest intent.
        """

        logger.info(
            f"[Scheduler] Processing EOD outcome from {engineer}"
        )

        outcome = self.slack_agent.parse_outcome_response(
            engineer=engineer,
            response_text=response_text
        )

        self.store.save_outcome(
            outcome
        )

        latest_intent = self.store.latest_intent(
            engineer
        )

        match = self._match_intent_to_outcome(
            engineer=engineer,
            intent=latest_intent,
            outcome=outcome.to_dict()
        )

        self.store.save_match(
            match
        )

        return {
            "engineer": engineer,
            "outcome": outcome.to_dict(),
            "intent_outcome_match": match.to_dict()
        }

    def detect_disengagement_and_checkin(
        self,
        engineer: str,
        snapshot,  # EngineeringSnapshot
        historical_snapshots: list[dict],
        attendance_7d: list[dict],
        check_in_data_7d: list[dict]
    ) -> dict:
        """
        Monitor engagement and trigger supportive check-in if needed.

        Called daily or as part of trend analysis.
        """

        logger.info(
            f"[Scheduler] Analyzing engagement for {engineer}"
        )

        engagement = self.engagement_detector.analyze_engagement(

            engineer=engineer,

            snapshot=snapshot,

            historical_snapshots=historical_snapshots,

            attendance_7d=attendance_7d,

            check_in_data_7d=check_in_data_7d

        )

        result = {

            "engineer": engineer,

            "engagement": engagement.to_dict(),

            "disengagement_checkin_sent": False

        }

        # Check if we should send supportive check-in
        if self.engagement_detector.should_trigger_disengagement_checkin(
            engagement
        ):

            reason = self.engagement_detector.get_disengagement_reason(
                engagement
            )

            logger.info(
                f"[Scheduler] Sending disengagement check-in to {engineer}"
            )

            # Get Slack ID (in practice, would look this up)
            slack_result = self.slack_agent.send_disengagement_checkin(

                engineer_slack_id=f"@{engineer}",  # Placeholder

                engineer_name=engineer,

                reason=reason

            )

            if slack_result["success"]:

                result["disengagement_checkin_sent"] = True

        return result

    def send_noreply_reminder(
        self,
        engineer: str,
        engineer_slack_id: str
    ) -> dict:
        """
        Send polite reminder if engineer didn't respond to check-in.

        Only one reminder - then log "no response" and move on.
        """

        logger.info(
            f"[Scheduler] Sending no-reply reminder to {engineer}"
        )

        result = self.slack_agent.send_non_response_reminder(

            engineer_slack_id=engineer_slack_id,

            engineer_name=engineer

        )

        if result.get("success"):

            self.store.record_reminder_sent(
                engineer
            )

        return result

    def send_recommended_disengagement_checkins(
        self,
        recommendations: list[dict],
        team_members: list[dict]
    ) -> list[dict]:
        """
        Send supportive check-ins for recommended disengagement signals.
        """

        team_members = self._filter_opted_in_members(
            team_members
        )

        by_name = {
            member.get("name"): member
            for member in team_members
        }

        results = []

        for recommendation in recommendations:

            engineer = recommendation.get("engineer")

            member = by_name.get(engineer)

            if not member:

                continue

            reason = recommendation.get("reason") or "subtle disengagement signals"

            result = self.slack_agent.send_disengagement_checkin(
                engineer_slack_id=member.get("slack_id"),
                engineer_name=engineer,
                reason=reason
            )

            results.append(result)

        return results

    def send_pending_reminders(self) -> list[dict]:
        """
        Send one polite reminder for today's unanswered morning check-ins.
        """

        pending = self.store.pending_reminders()

        results = []

        for row in pending:

            result = self.send_noreply_reminder(
                engineer=row.get("engineer"),
                engineer_slack_id=row.get("slack_id")
            )

            results.append(result)

        return results

    def close_no_response_checkins(self) -> dict:
        """
        Close unanswered check-ins after a reminder has already been sent.
        """

        closed = self.store.close_no_responses()

        return {
            "closed_count": len(closed),
            "closed": closed
        }

    def set_engineer_consent(
        self,
        engineer: str,
        slack_id: str | None,
        opted_in: bool
    ) -> dict:

        return self.store.set_consent(
            engineer=engineer,
            slack_id=slack_id,
            opted_in=opted_in
        )

    def _filter_opted_in_members(
        self,
        team_members: list[dict]
    ) -> list[dict]:

        if not REQUIRE_AGENT_OPT_IN:

            return team_members

        filtered = [
            member
            for member in team_members
            if self.store.is_opted_in(
                engineer=member.get("name"),
                slack_id=member.get("slack_id")
            )
        ]

        skipped = len(team_members) - len(filtered)

        if skipped:

            logger.info(
                f"[Scheduler] Skipped {skipped} non-opted-in member(s)"
            )

        return filtered

    # ===== WEEKLY TASKS =====

    def run_weekly_digest(
        self,
        week_start: date,
        week_end: date,
        team_snapshots: list[dict],
        attendance_data: list[dict],
        blocker_data: list[dict],
        engagement_data: list[dict],
        ai_summary: str = ""
    ) -> dict:
        """
        Run Friday weekly digest generation.

        Creates comprehensive summary and flags for CTO attention.
        """

        logger.info(
            f"[Scheduler] Generating weekly digest for {week_start} to {week_end}"
        )

        if not team_snapshots:

            team_snapshots = HistoryStore().load_all()

        if not attendance_data:

            try:

                attendance_data = [
                    record.to_dict()
                    for record in AttendanceService().get_all_records()
                ]

            except Exception as exc:

                logger.warning(
                    f"[Scheduler] Attendance unavailable for weekly digest: {exc}"
                )

                attendance_data = []

        if not blocker_data:

            blocker_data = self.store.list_blockers(
                week_start,
                week_end
            )

        if not engagement_data:

            engagement_data = self._build_engagement_digest_data(
                week_start,
                week_end
            )

        if not ai_summary:

            matches = self.store.list_matches(
                week_start,
                week_end
            )

            ai_summary = self._summarize_intent_outcome_matches(
                matches
            )

        digest = self.digest_generator.generate_digest(

            week_start=week_start,

            week_end=week_end,

            team_snapshots=team_snapshots,

            attendance_data=attendance_data,

            blocker_data=blocker_data,

            engagement_data=engagement_data,

            ai_summary=ai_summary

        )

        result = {

            "digest": digest.to_dict(),

            "message": self._format_digest_message(digest)

        }

        logger.info(
            "[Scheduler] Weekly digest complete"
        )

        return result

    def _match_intent_to_outcome(
        self,
        engineer: str,
        intent: dict | None,
        outcome: dict
    ) -> IntentOutcomeMatch:

        if not intent:

            return IntentOutcomeMatch(
                engineer=engineer,
                date=date.today(),
                intent="",
                outcome=outcome.get("outcome", ""),
                matched=False,
                match_score=0.0,
                blockers_actual=outcome.get("additional_blockers", []),
                analysis="No morning intent was found for comparison."
            )

        intent_text = intent.get("intent", "")

        outcome_text = outcome.get("outcome", "")

        intent_tokens = self._keywords(intent_text)

        outcome_tokens = self._keywords(outcome_text)

        overlap = intent_tokens.intersection(outcome_tokens)

        token_score = (
            len(overlap) / max(len(intent_tokens), 1)
            if intent_tokens
            else 0.0
        )

        semantic_score = SequenceMatcher(
            None,
            intent_text.lower(),
            outcome_text.lower()
        ).ratio()

        completion_bonus = 0.25 if outcome.get("achieved_intent", False) else 0.0

        blocker_penalty = 0.15 if outcome.get("additional_blockers") else 0.0

        score = min(
            1.0,
            max(token_score, semantic_score) + completion_bonus - blocker_penalty
        )

        matched = score >= 0.5

        analysis = (
            "Outcome appears aligned with stated intent."
            if matched
            else "Outcome may differ from stated intent; review context before drawing conclusions."
        )

        return IntentOutcomeMatch(
            engineer=engineer,
            date=date.today(),
            intent=intent_text,
            outcome=outcome_text,
            matched=matched,
            match_score=round(score, 2),
            blockers_stated=intent.get("blockers", []),
            blockers_actual=outcome.get("additional_blockers", []),
            analysis=analysis
        )

    @staticmethod
    def _keywords(text: str) -> set[str]:

        stopwords = {
            "the", "and", "for", "with", "that", "this", "today", "will",
            "work", "working", "on", "to", "a", "an", "is", "are", "i",
            "we", "be", "it", "of", "in", "my"
        }

        words = [
            "".join(ch for ch in word.lower() if ch.isalnum())
            for word in text.split()
        ]

        return {
            word
            for word in words
            if len(word) >= 3 and word not in stopwords
        }

    def _build_engagement_digest_data(
        self,
        week_start: date,
        week_end: date
    ) -> list[dict]:

        intents = self.store.list_intents(
            week_start,
            week_end
        )

        by_engineer = {}

        for intent in intents:

            engineer = intent.get("engineer")

            if not engineer:

                continue

            item = by_engineer.setdefault(
                engineer,
                {
                    "engineer": engineer,
                    "responded": True,
                    "tone": [],
                    "sentiment_trend": "neutral",
                    "disengagement_risk": "low"
                }
            )

            item["tone"].append(
                intent.get("tone", "neutral")
            )

        for item in by_engineer.values():

            tones = item.pop("tone")

            negative = tones.count("negative")

            positive = tones.count("positive")

            if negative > positive:

                item["sentiment_trend"] = "negative"

                item["disengagement_risk"] = "medium"

            elif positive > negative:

                item["sentiment_trend"] = "positive"

        return list(by_engineer.values())

    @staticmethod
    def _summarize_intent_outcome_matches(
        matches: list[dict]
    ) -> str:

        if not matches:

            return "No intent/outcome responses were recorded for this period."

        matched = sum(
            1
            for item in matches
            if item.get("matched")
        )

        rate = matched / len(matches) * 100

        return (
            f"Intent/outcome alignment was {rate:.0f}% "
            f"({matched}/{len(matches)} recorded outcomes)."
        )

    def _format_digest_message(
        self,
        digest
    ) -> str:
        """
        Format digest as Slack message for CTO.
        """

        message = (
            f"📊 **Weekly Engineering Digest** "
            f"({digest.week_start} to {digest.week_end})\n\n"
            f"**Trends**\n"
            f"• Attendance: {digest.attendance_trend}\n"
            f"• Velocity: {digest.velocity_trend}\n"
            f"• Sentiment: {digest.sentiment_trend}\n\n"
            f"**Blockers**\n"
            f"• Raised this week: {digest.blockers_raised}\n"
            f"• Resolved: {digest.blockers_resolved}\n\n"
        )

        if digest.disengaged_engineers:

            message += (
                f"**⚠️ Attention Needed**\n"
                f"• Disengagement signals: {', '.join(digest.disengaged_engineers)}\n\n"
            )

        message += "**Observations**\n"

        for obs in digest.team_observations:

            message += f"• {obs}\n"

        if digest.ai_summary:

            message += f"\n**AI Summary**\n{digest.ai_summary}\n"

        return message

    # ===== UTILITY METHODS =====

    def get_agent_status(self) -> dict:
        """
        Get current status of all agent services.
        """

        return {

            "timestamp": datetime.now().isoformat(),

            "slack_agent": "running",

            "engagement_detector": "running",

            "blocker_escalator": "running",

            "digest_generator": "running",

            "storage": self.store.status_summary(),

            "guardrails": {
                "transparency": "Agent check-ins identify what they collect and why.",
                "aggregate_first": "CTO reporting defaults to team-level summaries and active blockers.",
                "supportive_tone": "Messages are phrased as help-oriented check-ins, not punitive scoring.",
                "opt_in_pilot": "Designed for a consented Slack pilot before wider rollout."
            },

            "consent": {
                "required": REQUIRE_AGENT_OPT_IN,
                "members": self.store.list_consent()
            },

            "overall_status": "operational"

        }
