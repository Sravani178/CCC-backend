"""
Blocker Escalation Service - Detects and escalates blockers.

Responsibilities:
- Detect blockers from check-in responses
- Suggest helpers based on code ownership
- Flag on CTO dashboard immediately
- Track blocker resolution
"""

from datetime import datetime
from typing import Optional

from app.models.agent_models import BlockerAlert
from app.services.code_ownership_service import CodeOwnershipService
from app.utils.logger import logger


class BlockerEscalationService:
    """
    Manages blocker detection and escalation workflow.

    When a blocker is detected:
    1. Extract blocker text
    2. Find suggested helper (code ownership)
    3. Create alert
    4. Flag CTO dashboard
    5. Track resolution
    """

    def __init__(self):

        logger.debug(
            "BlockerEscalationService initialized"
        )

        self.code_ownership = CodeOwnershipService()

    def detect_blocker(
        self,
        engineer: str,
        response_text: str
    ) -> Optional[BlockerAlert]:
        """
        Detect if response contains blocker mentions.

        Returns BlockerAlert if blocker detected, None otherwise.
        """

        logger.debug(
            f"[Blocker] Checking for blockers in {engineer}'s response"
        )

        # Blocker keywords
        blocker_patterns = [

            "blocked by",

            "waiting for",

            "depends on",

            "stuck on",

            "can't proceed",

            "issue with",

            "problem with",

            "need help",

            "need access",

            "need approval",

        ]

        detected_blocker = None

        for pattern in blocker_patterns:

            if pattern.lower() in response_text.lower():

                # Extract context around blocker
                idx = response_text.lower().find(
                    pattern.lower()
                )

                context_start = max(0, idx - 50)

                context_end = min(
                    len(response_text),
                    idx + 150
                )

                detected_blocker = response_text[
                    context_start:context_end
                ]

                logger.info(
                    f"[Blocker] Detected for {engineer}: {pattern}"
                )

                break

        if not detected_blocker:

            logger.debug(
                f"[Blocker] No blocker detected for {engineer}"
            )

            return None

        # Find suggested helper
        suggested_helper, helper_reason = self._find_helper(
            detected_blocker
        )

        # Create alert
        alert = BlockerAlert(

            engineer=engineer,

            blocker_text=detected_blocker,

            source="check_in",

            mentioned_at=datetime.now(),

            flagged_at=datetime.now(),

            suggested_helper=suggested_helper,

            helper_reason=helper_reason,

            resolved=False

        )

        logger.info(
            f"[Blocker] Alert created for {engineer} "
            f"(helper: {suggested_helper})"
        )

        return alert

    def _find_helper(
        self,
        blocker_text: str
    ) -> tuple[Optional[str], str]:
        """
        Suggest helper from CODEOWNERS when present, with fallback ownership.
        """

        logger.debug(
            f"[Blocker] Finding helper for: {blocker_text[:100]}"
        )

        helper, reason = self.code_ownership.suggest_helper(
            blocker_text
        )

        if helper:

            logger.debug(
                f"[Blocker] Suggested helper {helper}: {reason}"
            )

            return helper, reason

        logger.debug(
            "[Blocker] No area match, no helper suggested"
        )

        return None, ""

    def _find_helper_legacy(
        self,
        blocker_text: str
    ) -> Optional[str]:
        """
        Suggest a helper based on blocker content and code ownership.

        Looks for keywords matching our code ownership map.
        """

        logger.debug(
            f"[Blocker] Finding helper for: {blocker_text[:100]}"
        )

        blocker_lower = blocker_text.lower()

        for area, owners in self.code_ownership.items():

            if area in blocker_lower:

                helper = owners[0]  # Pick first owner

                logger.debug(
                    f"[Blocker] Matched area '{area}' → suggesting {helper}"
                )

                return helper

        # If no match, suggest a default
        logger.debug(
            "[Blocker] No area match, no helper suggested"
        )

        return None

    def flag_cto_dashboard(
        self,
        alert: BlockerAlert
    ) -> dict:
        """
        Flag blocker on CTO dashboard for immediate attention.

        In production, this would POST to a dashboard API.
        For now, logs to history/storage.
        """

        logger.info(
            f"[Blocker] Flagging CTO dashboard: {alert.engineer}'s blocker"
        )

        dashboard_item = {

            "type": "blocker_alert",

            "priority": "high",

            "engineer": alert.engineer,

            "blocker": alert.blocker_text,

            "suggested_helper": alert.suggested_helper,

            "reason": alert.helper_reason,

            "flagged_at": alert.flagged_at.isoformat(),

            "action": (
                f"Consider reaching out to {alert.engineer} "
                f"to unblock. "
                f"{alert.suggested_helper} may be able to help."
            ),

        }

        logger.debug(
            f"[Blocker] Dashboard item: {dashboard_item}"
        )

        return dashboard_item

    def mark_resolved(
        self,
        alert: BlockerAlert,
        resolution_notes: str = ""
    ) -> BlockerAlert:
        """
        Mark blocker as resolved.
        """

        alert.resolved = True

        alert.resolved_at = datetime.now()

        logger.info(
            f"[Blocker] Marked resolved for {alert.engineer}"
        )

        return alert

    def create_blocker_summary(
        self,
        blockers: list[BlockerAlert]
    ) -> dict:
        """
        Create summary of blockers for weekly digest.
        """

        logger.debug(
            f"[Blocker] Creating summary for {len(blockers)} blockers"
        )

        raised = sum(
            1 for b in blockers
            if not b.resolved
        )

        resolved = sum(
            1 for b in blockers
            if b.resolved
        )

        by_engineer = {}

        for blocker in blockers:

            if blocker.engineer not in by_engineer:

                by_engineer[blocker.engineer] = []

            by_engineer[blocker.engineer].append(
                blocker.blocker_text
            )

        return {

            "total_raised": raised + resolved,

            "currently_open": raised,

            "resolved_this_week": resolved,

            "by_engineer": by_engineer,

            "resolution_rate": (
                resolved / (raised + resolved) * 100
                if (raised + resolved) > 0
                else 0
            ),

        }
