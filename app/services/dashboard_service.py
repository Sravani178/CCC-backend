from app.dashboard.dashboard import DashboardBuilder
from app.models.engineering_context import EngineeringContext
from app.services.ai_service import AIService
from app.services.intelligence_service import IntelligenceService
from app.services.signal_service import SignalService
from app.services.trend_service import TrendService
from app.services.cto_dashboard_service import CTODashboardService
from app.services.health_check_service import HealthCheckService
from app.services.engineer_trend_service import EngineerTrendService
from app.services.disengagement_automation_service import DisengagementAutomationService
from app.services.validation_service import ValidationService, ErrorRecoveryService
from app.storage.history_store import HistoryStore
from app.storage.agent_store import AgentStore
from app.storage.dashboard_cache import DashboardCacheStore
from app.slack.message_builder import SlackMessageBuilder
from app.slack.slack_client import SlackClientWrapper
from app.utils.logger import logger

try:
    from app.config import SLACK_CHANNEL_ID, DASHBOARD_CACHE_TTL_SECONDS
except Exception:
    SLACK_CHANNEL_ID = ""
    DASHBOARD_CACHE_TTL_SECONDS = 300


class DashboardService:
    """
    Engineering Dashboard Orchestrator.

    Workflow

    GitHub + Attendance
            ↓
    EngineeringSnapshot
            ↓
    Trend
            ↓
    Intelligence
            ↓
    AI
            ↓
    Dashboard
            ↓
    CTO Dashboard (executive view)
            ↓
    Slack
    
    Features
    --------
    - Error recovery with fallbacks
    - Data validation at critical points
    - Health monitoring
    - Executive CTO dashboard
    - Comprehensive logging
    
    Logging Strategy
    ----------------
    - INFO: Major pipeline stages
    - DEBUG: Signal collection details
    - WARNING: Non-critical issues (e.g., unavailable data)
    - ERROR: Critical failures that affect output
    """

    def __init__(
        self,
        owner: str,
        repo: str
    ):

        self.owner = owner
        self.repo = repo

        logger.debug(
            f"Initializing DashboardService for {owner}/{repo}"
        )

        self.signal_service = SignalService(
            owner,
            repo
        )

        self.history = HistoryStore()

        self.agent_store = AgentStore()

        self.dashboard_cache = DashboardCacheStore()

        self.trend_service = TrendService()

        self.intelligence_service = IntelligenceService()

        self.ai_service = AIService()

        self.dashboard_builder = DashboardBuilder()

        self.message_builder = SlackMessageBuilder()

        self.slack = SlackClientWrapper()

        # New services for reliability and CTO experience
        self.validation = ValidationService()

        self.recovery = ErrorRecoveryService()

        self.health = HealthCheckService()

        self.cto_dashboard = CTODashboardService()

        self.engineer_trends = EngineerTrendService()

        self.disengagement = DisengagementAutomationService()

    def get_dashboard(
        self,
        force_refresh: bool = False
    ):

        logger.info(
            f"[Pipeline] Starting dashboard generation for {self.repo}"
        )

        if (
            not force_refresh
            and self.dashboard_cache.is_fresh(DASHBOARD_CACHE_TTL_SECONDS)
        ):

            cached = self.dashboard_cache.load_latest_payload()

            if cached:

                logger.info(
                    "[Pipeline] Returning cached dashboard response"
                )

                cached["cache"] = {
                    "hit": True,
                    "ttl_seconds": DASHBOARD_CACHE_TTL_SECONDS
                }

                return cached

        #
        # Collect engineering signals
        #

        logger.debug(
            "[Pipeline] Step 1: Collecting engineering signals..."
        )

        try:

            snapshot = self.signal_service.collect()

        except Exception as e:

            logger.error(
                f"[Pipeline] Signal collection failed: {e}. Using fallback."
            )

            snapshot = self.recovery.get_default_snapshot(
                self.owner,
                self.repo
            )

            snapshot.github.collection_status = "error"

            snapshot.github.collection_error = str(e)

        # Validate snapshot
        if not self.validation.validate_snapshot(snapshot):

            logger.warning(
                "[Pipeline] Snapshot validation failed. Using fallback."
            )

            snapshot = self.recovery.get_default_snapshot(
                self.owner,
                self.repo
            )

            snapshot.github.collection_status = "validation_failed"

            snapshot.github.collection_error = "Snapshot validation failed."

        logger.debug(
            f"[Pipeline] Signals collected - "
            f"github_score={snapshot.github.engineering_score}, "
            f"attendance={snapshot.attendance.status}"
        )

        #
        # Previous history
        #

        logger.debug(
            "[Pipeline] Step 2: Loading historical snapshot..."
        )

        previous = None

        try:

            previous = self.history.load_latest()

            if previous:

                logger.debug(
                    "[Pipeline] Previous snapshot loaded from history"
                )

            else:

                logger.debug(
                    "[Pipeline] No previous snapshot found (first run)"
                )

        except Exception as e:

            logger.warning(
                f"[Pipeline] History loading failed: {e}. Continuing without history."
            )

        #
        # Trend
        #

        logger.debug(
            "[Pipeline] Step 3: Computing trends..."
        )

        try:

            trend = self.trend_service.execute(
                snapshot=snapshot,
                previous_snapshot=previous
            )

        except Exception as e:

            logger.error(
                f"[Pipeline] Trend computation failed: {e}. Using fallback."
            )

            trend = self.recovery.get_default_trend(previous)

        logger.debug(
            f"[Pipeline] Trend computed - status={trend.status}, "
            f"score_change={trend.score_change}"
        )

        #
        # Intelligence
        #

        logger.debug(
            "[Pipeline] Step 4: Generating engineering intelligence..."
        )

        try:

            intelligence = self.intelligence_service.execute(
                snapshot
            )

        except Exception as e:

            logger.error(
                f"[Pipeline] Intelligence generation failed: {e}. Using fallback."
            )

            intelligence = self.recovery.get_default_intelligence()

        logger.debug(
            f"[Pipeline] Intelligence generated - "
            f"productivity={intelligence.productivity}, "
            f"risk={intelligence.risk_level}"
        )

        #
        # Context
        #

        logger.debug(
            "[Pipeline] Step 5: Building engineering context..."
        )

        context = EngineeringContext(
            snapshot=snapshot,
            trend=trend,
            intelligence=intelligence
        )

        logger.debug(
            "[Pipeline] Engineering context assembled"
        )

        #
        # AI
        #

        logger.debug(
            "[Pipeline] Step 6: Generating AI analysis..."
        )

        try:

            ai_report = self.ai_service.execute(
                context
            )

            if not self.validation.validate_ai_report(ai_report):

                logger.warning(
                    "[Pipeline] AI report validation failed. Using fallback."
                )

                ai_report = self.recovery.get_default_ai_report()

            logger.debug(
                f"[Pipeline] AI report generated with "
                f"{len(ai_report.recommendations)} recommendations"
            )

        except Exception as e:

            logger.error(
                f"[Pipeline] AI analysis failed: {e}. Using fallback."
            )

            ai_report = self.recovery.get_default_ai_report()

        #
        # Save snapshot
        #

        logger.debug(
            "[Pipeline] Step 7: Saving snapshot to history..."
        )

        try:

            self.history.save_snapshot(

                owner=self.owner,

                repo=self.repo,

                metrics=snapshot.github.to_dict()

            )

            logger.debug(
                "[Pipeline] Snapshot saved successfully"
            )

        except Exception as e:

            logger.warning(
                f"[Pipeline] Failed to save snapshot: {e}"
            )

            # Don't fail the pipeline for history storage issues

        #
        # Dashboard
        #

        logger.debug(
            "[Pipeline] Step 8: Building dashboard JSON..."
        )

        dashboard = self.dashboard_builder.build(

            snapshot=snapshot,

            trend=trend,

            ai_report=ai_report

        )

        #
        # CTO Dashboard (Executive Summary)
        #

        logger.debug(
            "[Pipeline] Step 9: Building CTO executive dashboard..."
        )

        cto_dashboard = self.cto_dashboard.generate_cto_dashboard(

            snapshot=snapshot,

            trend=trend,

            intelligence=intelligence,

            ai_report=ai_report,

            historical_data=None  # Could load multiple if needed

        )

        dashboard["engineer_trends"] = self.engineer_trends.execute(
            current_contributors=snapshot.github.contributors,
            previous_snapshot=previous
        )

        disengagement = self.disengagement.analyze(
            snapshot=snapshot,
            historical_snapshots=self.history.load_all()
        )

        agent_summary = self.agent_store.status_summary()

        stored_blockers = self.agent_store.list_blockers()

        cto_dashboard["agent_loop"] = {
            "summary": agent_summary,
            "open_blockers": [
                blocker
                for blocker in stored_blockers
                if not blocker.get("resolved")
            ],
            "intent_outcome_matches": self.agent_store.list_matches(),
            "disengagement": disengagement
        }

        dashboard["signals"]["agent"] = agent_summary

        dashboard["signals"]["disengagement"] = disengagement

        #
        # Health Check
        #

        logger.debug(
            "[Pipeline] Step 10: Running system health check..."
        )

        health = self.health.full_system_health()

        health_report = self.health.get_health_report(health)

        logger.info(
            f"[Pipeline] Dashboard generated successfully for {self.repo}"
        )

        response = {

            "dashboard": dashboard,

            "cto_dashboard": cto_dashboard,

            "health": health_report,

            "generated_at": dashboard.get("generated_at"),

            "cache": {
                "hit": False,
                "ttl_seconds": DASHBOARD_CACHE_TTL_SECONDS
            }

        }

        try:

            self.dashboard_cache.save(
                response
            )

        except Exception as e:

            logger.warning(
                f"[Pipeline] Failed to save dashboard cache: {e}"
            )

        # Return comprehensive dashboard
        return response

    def build_slack_message(
        self,
        dashboard
    ):

        dashboard_payload = dashboard.get(
            "dashboard",
            dashboard
        )

        return self.message_builder.build(
            dashboard_payload
        )

    def send_slack_report(
        self,
        dashboard
    ):

        message = self.build_slack_message(
            dashboard
        )

        if not SLACK_CHANNEL_ID:

            logger.warning(
                "SLACK_CHANNEL_ID not configured."
            )

            return {
                "success": False,
                "reason": "missing_channel"
            }

        response = self.slack.post_message(
            message,
            SLACK_CHANNEL_ID
        )

        return response

    def post_dashboard_report(self):

        dashboard = self.get_dashboard()

        slack = self.send_slack_report(
            dashboard
        )

        slack_success = slack.get(
            "success",
            bool(slack.get("ok", False))
        )

        response = {

            "success": slack_success,

            "status": "success" if slack_success else "failed",

            "dashboard": dashboard,

            "slack": slack

        }

        if not slack_success:

            response["reason"] = slack.get(
                "reason",
                "slack_post_failed"
            )

        return response
