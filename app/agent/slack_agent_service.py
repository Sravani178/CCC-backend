"""
Slack Agent Service - Handles proactive check-ins and response parsing.

Responsibilities:
- Send daily check-in DMs
- Parse intent and blockers from responses
- Handle non-responses
- Extract sentiment and tone
"""

from datetime import date, datetime
from typing import Optional

from app.models.agent_models import DailyIntent, BlockerAlert
from app.models.agent_models import DailyOutcome
from app.slack.slack_client import SlackClientWrapper
from app.utils.logger import logger


class SlackAgentService:
    """
    Proactive Slack agent for daily team check-ins.

    Workflow:
    - Daily 10am: Send "What are you focused on?" DM to each engineer
    - Parse response: Extract intent, blockers, tone
    - End of day (optional): Send follow-up check-in
    - Track response rate and sentiment
    """

    def __init__(self):

        self.slack = SlackClientWrapper()

        logger.debug(
            "SlackAgentService initialized"
        )

    def send_daily_checkin(
        self,
        engineer_slack_id: str,
        engineer_name: str
    ) -> dict:
        """
        Send morning check-in DM to engineer.

        Returns success/failure status.
        """

        logger.info(
            f"[Agent] Sending daily check-in to {engineer_name}"
        )

        message = (
            f"Hey {engineer_name}! 👋\n\n"
            f"Quick check-in: What are you focused on today? "
            f"Anything blocking you?\n\n"
            f"Just reply here and I'll keep track. "
            f"This helps us stay unblocked and on track."
        )

        try:

            response = self.slack.post_direct_message(

                user_id=engineer_slack_id,

                message=message

            )

            logger.debug(
                f"[Agent] Daily check-in sent to {engineer_name}: {response.get('ts')}"
            )

            return {
                "success": True,
                "engineer": engineer_name,
                "message_ts": response.get("ts"),
                "sent_at": datetime.now().isoformat()
            }

        except Exception as e:

            logger.error(
                f"[Agent] Failed to send check-in to {engineer_name}: {e}"
            )

            return {
                "success": False,
                "engineer": engineer_name,
                "error": str(e)
            }

    def send_eod_checkin(
        self,
        engineer_slack_id: str,
        engineer_name: str,
        stated_intent: Optional[str] = None
    ) -> dict:
        """
        Send end-of-day follow-up check-in.

        Optional - helps close intent vs outcome loop.
        """

        logger.info(
            f"[Agent] Sending EOD check-in to {engineer_name}"
        )

        if stated_intent:

            message = (
                f"Hi {engineer_name}! 🌅\n\n"
                f"End of day check: You said you'd focus on:\n"
                f"  _\"{stated_intent}\"_\n\n"
                f"How did that go? Did you hit what you planned?\n\n"
                f"No judgment—just helping us understand blockers and patterns."
            )

        else:

            message = (
                f"Hi {engineer_name}! 🌅\n\n"
                f"How did your day go? "
                f"Anything you didn't expect or need help with?\n\n"
                f"Helpful for the team to know what's trending."
            )

        try:

            response = self.slack.post_direct_message(

                user_id=engineer_slack_id,

                message=message

            )

            logger.debug(
                f"[Agent] EOD check-in sent to {engineer_name}: {response.get('ts')}"
            )

            return {
                "success": True,
                "engineer": engineer_name,
                "message_ts": response.get("ts"),
                "sent_at": datetime.now().isoformat()
            }

        except Exception as e:

            logger.error(
                f"[Agent] Failed to send EOD check-in to {engineer_name}: {e}"
            )

            return {
                "success": False,
                "engineer": engineer_name,
                "error": str(e)
            }

    def send_disengagement_checkin(
        self,
        engineer_slack_id: str,
        engineer_name: str,
        reason: str
    ) -> dict:
        """
        Send supportive check-in when disengagement detected.

        Never accusatory - focuses on support.
        """

        logger.info(
            f"[Agent] Sending supportive check-in to {engineer_name} "
            f"(reason: {reason})"
        )

        message = (
            f"Hey {engineer_name}, hope all is well! 🙂\n\n"
            f"I noticed a couple of things that might suggest "
            f"something's on your plate:\n"
            f"  • {reason}\n\n"
            f"No pressure at all—just wanted to check in. "
            f"Anything we can help with? Any blockers or context switches happening?\n\n"
            f"I'm here if you want to chat."
        )

        try:

            response = self.slack.post_direct_message(

                user_id=engineer_slack_id,

                message=message

            )

            logger.debug(
                f"[Agent] Supportive check-in sent to {engineer_name}"
            )

            return {
                "success": True,
                "engineer": engineer_name,
                "message_ts": response.get("ts"),
                "sent_at": datetime.now().isoformat()
            }

        except Exception as e:

            logger.error(
                f"[Agent] Failed to send supportive check-in: {e}"
            )

            return {
                "success": False,
                "engineer": engineer_name,
                "error": str(e)
            }

    def parse_intent_response(
        self,
        engineer: str,
        response_text: str
    ) -> DailyIntent:
        """
        Parse check-in response to extract:
        - Intent (what they plan to do)
        - Blockers (things blocking them)
        - Tone/sentiment
        """

        logger.debug(
            f"[Agent] Parsing intent response from {engineer}"
        )

        blockers = self._extract_blockers(
            response_text
        )

        # Simple sentiment detection
        positive_words = ["great", "good", "excited", "love", "awesome", "perfect"]
        negative_words = ["stuck", "issue", "problem", "blocked", "frustrated"]

        tone = "neutral"

        if any(word in response_text.lower() for word in positive_words):
            tone = "positive"

        elif any(word in response_text.lower() for word in negative_words):
            tone = "negative"

        logger.debug(
            f"[Agent] Parsed: {len(blockers)} blockers, tone={tone}"
        )

        return DailyIntent(

            engineer=engineer,

            date=date.today(),

            intent=response_text[:500],  # First 500 chars as intent

            blockers=blockers,

            tone=tone,

            responded_at=datetime.now(),

            raw_response=response_text

        )

    def parse_outcome_response(
        self,
        engineer: str,
        response_text: str
    ) -> DailyOutcome:
        """
        Parse an end-of-day response into an outcome record.
        """

        logger.debug(
            f"[Agent] Parsing outcome response from {engineer}"
        )

        text = response_text.lower()

        achieved_words = [
            "done",
            "completed",
            "finished",
            "shipped",
            "merged",
            "yes",
            "achieved"
        ]

        missed_words = [
            "not done",
            "didn't",
            "couldn't",
            "blocked",
            "stuck",
            "no"
        ]

        achieved = any(word in text for word in achieved_words)

        if any(word in text for word in missed_words):

            achieved = False

        negative_words = ["stuck", "issue", "problem", "blocked", "frustrated"]

        positive_words = ["great", "good", "done", "completed", "shipped", "merged"]

        sentiment = "neutral"

        if any(word in text for word in positive_words):

            sentiment = "positive"

        if any(word in text for word in negative_words):

            sentiment = "negative"

        return DailyOutcome(

            engineer=engineer,

            date=date.today(),

            outcome=response_text[:500],

            achieved_intent=achieved,

            additional_blockers=self._extract_blockers(response_text),

            sentiment=sentiment,

            responded_at=datetime.now()

        )

    def _extract_blockers(
        self,
        response_text: str
    ) -> list[str]:

        blocker_patterns = [
            "blocked by",
            "blocking",
            "blocked",
            "stuck on",
            "waiting for",
            "depends on",
            "pending",
            "issue with",
            "problem with",
            "need help",
            "need access",
            "need approval"
        ]

        lowered = response_text.lower()

        blockers = []

        for pattern in blocker_patterns:

            idx = lowered.find(pattern)

            if idx == -1:

                continue

            context = response_text[idx: idx + 180].strip()

            if context and context not in blockers:

                blockers.append(context)

        return blockers

    def send_non_response_reminder(
        self,
        engineer_slack_id: str,
        engineer_name: str
    ) -> dict:
        """
        Send polite reminder if engineer didn't respond to check-in.

        One reminder only - then log "no response" and move on.
        """

        logger.info(
            f"[Agent] Sending reminder to {engineer_name}"
        )

        message = (
            f"Quick follow-up, {engineer_name}! ✌️\n\n"
            f"Just noticed I didn't hear back on the morning check-in. "
            f"No worries if you're heads-down—just let me know when you get a sec "
            f"what you're working on and if anything's blocking you.\n\n"
            f"Thanks!"
        )

        try:

            response = self.slack.post_direct_message(

                user_id=engineer_slack_id,

                message=message

            )

            logger.debug(
                f"[Agent] Reminder sent to {engineer_name}"
            )

            return {
                "success": True,
                "engineer": engineer_name,
                "message_ts": response.get("ts"),
                "sent_at": datetime.now().isoformat()
            }

        except Exception as e:

            logger.error(
                f"[Agent] Failed to send reminder: {e}"
            )

            return {
                "success": False,
                "engineer": engineer_name,
                "error": str(e)
            }

    def extract_blocker_alert(
        self,
        engineer: str,
        intent: DailyIntent
    ) -> Optional[BlockerAlert]:
        """
        If blocker detected in intent, create alert.
        """

        if not intent.blockers:

            return None

        logger.info(
            f"[Agent] Blocker detected for {engineer}: {intent.blockers}"
        )

        blocker_text = " | ".join(intent.blockers)

        return BlockerAlert(

            engineer=engineer,

            blocker_text=blocker_text,

            source="check_in",

            mentioned_at=datetime.now()

        )
