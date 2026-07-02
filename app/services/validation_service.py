"""
Data Validation and Error Recovery Service - Ensures system reliability.

Provides:
- Input validation
- Error recovery strategies
- Fallback values
- Data sanitization
- Exception handling
- Retry logic
"""

from typing import Optional, Any

from app.utils.logger import logger


class ValidationService:
    """
    Validates data at critical points.

    Prevents bad data from propagating through the system.
    """

    @staticmethod
    def validate_snapshot(snapshot) -> bool:
        """
        Validate EngineeringSnapshot integrity.

        Returns True if valid, logs and returns False if invalid.
        """

        logger.debug(
            "[Validation] Validating EngineeringSnapshot"
        )

        try:

            # Check required fields
            assert snapshot is not None, "Snapshot is None"
            assert snapshot.repository, "Missing repository"
            assert snapshot.owner, "Missing owner"
            assert snapshot.github is not None, "Missing GitHub signal"
            assert snapshot.attendance is not None, "Missing Attendance signal"

            # Validate GitHub signal
            assert snapshot.github.commits >= 0, "Commits cannot be negative"
            assert snapshot.github.engineering_score >= 0, "Score cannot be negative"
            assert snapshot.github.engineering_score <= 100, "Score cannot exceed 100"

            # Validate attendance signal
            assert snapshot.attendance.hours >= 0, "Hours cannot be negative"

            logger.debug(
                "[Validation] Snapshot validation passed"
            )

            return True

        except AssertionError as e:

            logger.warning(
                f"[Validation] Snapshot validation failed: {e}"
            )

            return False

        except Exception as e:

            logger.error(
                f"[Validation] Unexpected validation error: {e}"
            )

            return False

    @staticmethod
    def validate_ai_report(report) -> bool:
        """
        Validate AIReportModel.
        """

        logger.debug(
            "[Validation] Validating AI report"
        )

        try:

            assert report is not None, "Report is None"
            assert report.summary, "Missing summary"
            assert isinstance(report.recommendations, list), "Recommendations must be a list"

            logger.debug(
                "[Validation] AI report validation passed"
            )

            return True

        except Exception as e:

            logger.warning(
                f"[Validation] AI report validation failed: {e}"
            )

            return False

    @staticmethod
    def sanitize_slack_message(message: str) -> str:
        """
        Sanitize message for Slack (prevent formatting issues).

        Returns safe message string.
        """

        if not message:
            return ""

        # Remove potential Slack formatting issues
        message = message.replace("```", "` ` `")  # Escape code blocks
        message = message[:4000]  # Slack message limit

        return message.strip()

    @staticmethod
    def validate_attendance_record(record) -> bool:
        """
        Validate attendance data.
        """

        try:

            assert record is not None, "Record is None"
            assert record.employee, "Missing employee"
            assert record.status in ["present", "absent", "unknown"], "Invalid status"
            assert record.hours >= 0, "Hours cannot be negative"

            return True

        except Exception as e:

            logger.warning(
                f"[Validation] Attendance record validation failed: {e}"
            )

            return False


class ErrorRecoveryService:
    """
    Provides error recovery and fallback mechanisms.

    Ensures system continues operating even when components fail.
    """

    @staticmethod
    def get_default_snapshot(owner: str, repo: str):
        """
        Return safe default snapshot when collection fails.
        """

        logger.warning(
            f"[Recovery] Using default snapshot for {owner}/{repo}"
        )

        from app.models.engineering_models import (
            EngineeringSnapshot,
            GitHubSignal,
            AttendanceSignal
        )

        return EngineeringSnapshot(

            repository=repo,

            owner=owner,

            github=GitHubSignal(

                commits=0,

                merged_prs=0,

                open_prs=0,

                closed_prs=0,

                open_issues=0,

                closed_issues=0,

                engineering_score=50,  # Neutral default

                collection_status="fallback",

                collection_error="GitHub metrics unavailable; using fallback snapshot."

            ),

            attendance=AttendanceSignal(

                present=False,

                hours=0.0,

                status="Unavailable"

            )

        )

    @staticmethod
    def get_default_trend(previous=None):
        """
        Return safe default trend when calculation fails.
        """

        logger.warning(
            "[Recovery] Using default trend"
        )

        from app.models.trend_models import TrendModel

        return TrendModel(

            status="stable",

            changes=["No historical data available"],

            score_change=0,

            commit_change=0,

            merged_pr_change=0,

            issue_change=0

        )

    @staticmethod
    def get_default_intelligence():
        """
        Return safe default intelligence when analysis fails.
        """

        logger.warning(
            "[Recovery] Using default intelligence"
        )

        from app.models.intelligence_models import IntelligenceResult

        return IntelligenceResult(

            productivity="Moderate",

            risk_level="Medium",

            blocker_detected=False,

            blockers=[],

            observations=[
                "System running in degraded mode",
                "Unable to load historical data",
                "Review metrics manually"
            ]

        )

    @staticmethod
    def get_default_ai_report():
        """
        Return safe default AI report when generation fails.
        """

        logger.warning(
            "[Recovery] Using default AI report"
        )

        from app.models.ai_models import AIReportModel

        return AIReportModel(

            summary=(
                "Engineering metrics collected successfully. "
                "AI analysis unavailable. Please review dashboard metrics directly."
            ),

            recommendations=[

                "Review current engineering metrics on dashboard",

                "Check system health status",

                "If issues persist, contact system administrator"

            ]

        )

    @staticmethod
    def retry_with_exponential_backoff(
        func,
        max_retries: int = 3,
        initial_delay: float = 1.0
    ):
        """
        Retry a function with exponential backoff.

        Returns result if successful, None if all retries exhausted.
        """

        logger.debug(
            f"[Recovery] Retrying {func.__name__} (max {max_retries} attempts)"
        )

        import time

        delay = initial_delay

        for attempt in range(1, max_retries + 1):

            try:

                logger.debug(
                    f"[Recovery] Attempt {attempt}/{max_retries}"
                )

                result = func()

                logger.debug(
                    f"[Recovery] Success on attempt {attempt}"
                )

                return result

            except Exception as e:

                logger.warning(
                    f"[Recovery] Attempt {attempt} failed: {e}"
                )

                if attempt < max_retries:

                    logger.debug(
                        f"[Recovery] Waiting {delay}s before retry..."
                    )

                    time.sleep(delay)

                    delay *= 2  # Exponential backoff

                else:

                    logger.error(
                        f"[Recovery] All {max_retries} attempts failed"
                    )

                    return None

    @staticmethod
    def safe_dict_get(data: dict, key: str, default: Any = None) -> Any:
        """
        Safely get dictionary value with fallback.

        Prevents KeyError and returns default on missing key.
        """

        try:

            return data.get(key, default)

        except Exception as e:

            logger.warning(
                f"[Recovery] Safe dict get failed: {e}"
            )

            return default

    @staticmethod
    def safe_list_access(data: list, index: int, default: Any = None) -> Any:
        """
        Safely access list element with fallback.

        Prevents IndexError and returns default on missing index.
        """

        try:

            if 0 <= index < len(data):

                return data[index]

            return default

        except Exception as e:

            logger.warning(
                f"[Recovery] Safe list access failed: {e}"
            )

            return default
