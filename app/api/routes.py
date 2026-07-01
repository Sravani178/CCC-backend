from datetime import date

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.agent.agent_scheduler_service import AgentSchedulerService
from app.api.dependencies import (
    get_agent_scheduler_service,
    get_agent_store,
    get_dashboard_cache_store,
    get_dashboard_service,
)
from app.services.dashboard_service import DashboardService
from app.slack.signature import SlackSignatureVerifier
from app.storage.agent_store import AgentStore
from app.storage.dashboard_cache import DashboardCacheStore

router = APIRouter(prefix="/api")


class TeamMemberRequest(BaseModel):

    slack_id: str

    name: str


class DailyCheckinsRequest(BaseModel):

    team_members: list[TeamMemberRequest] = Field(default_factory=list)


class CheckinResponseRequest(BaseModel):

    engineer: str

    response: str


class OutcomeResponseRequest(BaseModel):

    engineer: str

    response: str


class WeeklyDigestRequest(BaseModel):

    week_start: date

    week_end: date


class ConsentRequest(BaseModel):

    engineer: str

    opted_in: bool

    slack_id: str | None = None


@router.get("/dashboard")
def get_dashboard(
    refresh: bool = Query(False),
    service: DashboardService = Depends(get_dashboard_service)
):

    return service.get_dashboard(
        force_refresh=refresh
    )


@router.post("/dashboard/refresh")
def refresh_dashboard(
    service: DashboardService = Depends(get_dashboard_service)
):

    return service.get_dashboard(
        force_refresh=True
    )


@router.get("/dashboard/latest")
def get_latest_dashboard(
    cache: DashboardCacheStore = Depends(get_dashboard_cache_store)
):
    latest = cache.load_latest()

    if not latest:

        return {
            "status": "empty",
            "message": "No dashboard cache is available yet. Run /api/dashboard/refresh first."
        }

    return {
        "status": "success",
        "cached_at": latest.get("cached_at"),
        "dashboard": latest.get("payload")
    }


@router.post("/slack/report")
def post_report(
    service: DashboardService = Depends(get_dashboard_service)
):

    return service.post_dashboard_report()


@router.post("/slack/events")
async def slack_events(
    request: Request,
    x_slack_request_timestamp: str | None = Header(None),
    x_slack_signature: str | None = Header(None),
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Slack Events API receiver.

    Handles Slack URL verification and message events. Message events are
    stored as check-in responses by default. If a message starts with
    "eod:" or "outcome:", it is stored as an end-of-day outcome.
    """

    body = await request.body()

    verifier = SlackSignatureVerifier()

    if not verifier.verify(
        timestamp=x_slack_request_timestamp,
        signature=x_slack_signature,
        body=body
    ):

        return JSONResponse(
            status_code=401,
            content={
                "status": "error",
                "message": "Invalid Slack signature"
            }
        )

    payload = await request.json()

    if payload.get("type") == "url_verification":

        return {
            "challenge": payload.get("challenge")
        }

    if payload.get("type") != "event_callback":

        return {
            "status": "ignored"
        }

    event = payload.get("event", {})

    if event.get("bot_id") or event.get("subtype") == "bot_message":

        return {
            "status": "ignored",
            "reason": "bot_message"
        }

    if event.get("type") != "message":

        return {
            "status": "ignored",
            "reason": "unsupported_event"
        }

    text = event.get("text", "").strip()

    engineer = event.get("user") or "unknown"

    if not text:

        return {
            "status": "ignored",
            "reason": "empty_message"
        }

    lowered = text.lower()

    if lowered.startswith("eod:") or lowered.startswith("outcome:"):

        response_text = text.split(":", 1)[1].strip()

        result = scheduler.process_outcome_response(
            engineer=engineer,
            response_text=response_text
        )

    else:

        result = scheduler.process_checkin_response(
            engineer=engineer,
            response_text=text
        )

    return {
        "status": "success",
        "result": result
    }


@router.get("/health")
def health():

    return {
        "status": "healthy"
    }


# ===== AGENT ENDPOINTS (Agentic LLM) =====

@router.post("/agent/checkins/daily")
def run_daily_checkins(
    payload: DailyCheckinsRequest,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Trigger daily check-in DMs to team members.

    Called at ~10am each day.
    """

    team_members = [
        member.model_dump()
        for member in payload.team_members
    ]

    if not team_members:

        return {
            "status": "error",
            "message": "No team members provided"
        }

    results = scheduler.run_daily_checkins(
        team_members
    )

    return {
        "status": "success",
        "check_ins_sent": len([r for r in results if r["success"]]),
        "total": len(results),
        "results": results
    }


@router.post("/agent/checkins/response")
async def process_checkin_response(
    request: Request,
    payload: CheckinResponseRequest | None = None,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Process incoming check-in response from engineer.

    Parses intent, detects blockers, escalates if needed.
    """

    # In production, this would receive webhook from Slack

    engineer = payload.engineer if payload else request.query_params.get("engineer")
    response_text = payload.response if payload else request.query_params.get("response")

    if not engineer or not response_text:

        return {
            "status": "error",
            "message": "Missing engineer or response"
        }

    result = scheduler.process_checkin_response(

        engineer=engineer,

        response_text=response_text

    )

    return {
        "status": "success",
        "result": result
    }


@router.post("/agent/checkins/eod")
def run_eod_checkins(
    payload: DailyCheckinsRequest,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Trigger end-of-day check-in DMs to team members.
    """

    team_members = [
        member.model_dump()
        for member in payload.team_members
    ]

    if not team_members:

        return {
            "status": "error",
            "message": "No team members provided"
        }

    results = scheduler.run_eod_checkins(
        team_members
    )

    return {
        "status": "success",
        "check_ins_sent": len([r for r in results if r["success"]]),
        "total": len(results),
        "results": results
    }


@router.post("/agent/checkins/outcome")
async def process_outcome_response(
    request: Request,
    payload: OutcomeResponseRequest | None = None,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Process end-of-day outcome response and compare it with morning intent.
    """

    engineer = payload.engineer if payload else request.query_params.get("engineer")
    response_text = payload.response if payload else request.query_params.get("response")

    if not engineer or not response_text:

        return {
            "status": "error",
            "message": "Missing engineer or response"
        }

    result = scheduler.process_outcome_response(
        engineer=engineer,
        response_text=response_text
    )

    return {
        "status": "success",
        "result": result
    }


@router.post("/agent/checkins/reminders")
def send_pending_checkin_reminders(
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Send one polite reminder for unanswered morning check-ins.
    """

    results = scheduler.send_pending_reminders()

    return {
        "status": "success",
        "reminders_sent": len([r for r in results if r.get("success")]),
        "total": len(results),
        "results": results
    }


@router.post("/agent/checkins/close-no-response")
def close_no_response_checkins(
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Close unanswered check-ins after one reminder has already been sent.
    """

    return {
        "status": "success",
        "result": scheduler.close_no_response_checkins()
    }


@router.get("/agent/status")
def get_agent_status(
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Get current status of agentic loop components.
    """

    return scheduler.get_agent_status()


@router.get("/agent/checkins/history")
def get_checkin_history(
    store: AgentStore = Depends(get_agent_store)
):
    """
    Get stored check-in, outcome, blocker, and intent/outcome summary counts.
    """

    return {
        "status": "success",
        "summary": store.status_summary(),
        "intents": store.list_intents(),
        "outcomes": store.list_outcomes(),
        "matches": store.list_matches(),
        "blockers": store.list_blockers()
    }


@router.post("/agent/consent")
def set_agent_consent(
    payload: ConsentRequest,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Opt an engineer in or out of the agent pilot.
    """

    return {
        "status": "success",
        "consent": scheduler.set_engineer_consent(
            engineer=payload.engineer,
            slack_id=payload.slack_id,
            opted_in=payload.opted_in
        )
    }


@router.get("/agent/consent")
def get_agent_consent(
    store: AgentStore = Depends(get_agent_store)
):
    """
    Return current agent pilot consent records.
    """

    return {
        "status": "success",
        "consent": store.list_consent()
    }


@router.post("/agent/engagement/check")
def check_engagement(
    request: Request,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Check engagement of an engineer and trigger supportive check-in if needed.
    """

    # In production, would load actual snapshot and historical data

    engineer = request.query_params.get("engineer")

    if not engineer:

        return {
            "status": "error",
            "message": "No engineer specified"
        }

    # This is a simplified version - in production would load real data
    result = {
        "engineer": engineer,
        "status": "engagement_check_initiated"
    }

    return {
        "status": "success",
        "result": result
    }


@router.post("/agent/digest/weekly")
def generate_weekly_digest(
    payload: WeeklyDigestRequest,
    scheduler: AgentSchedulerService = Depends(get_agent_scheduler_service)
):
    """
    Generate Friday weekly digest for CTO.

    Compiles trends, blockers, sentiment, observations.
    """

    result = scheduler.run_weekly_digest(
        week_start=payload.week_start,
        week_end=payload.week_end,
        team_snapshots=[],
        attendance_data=[],
        blocker_data=[],
        engagement_data=[],
        ai_summary=""
    )

    return {
        "status": "success",
        "result": result
    }


# ===== CTO DASHBOARD & HEALTH ENDPOINTS =====

@router.get("/cto/dashboard")
def get_cto_dashboard(
    service: DashboardService = Depends(get_dashboard_service)
):
    """
    Get executive CTO dashboard.

    Provides:
    - Team health score
    - Critical alerts
    - Executive summary
    - Actionable recommendations
    - System health status
    - Quick actions
    """

    dashboard = service.get_dashboard()

    # Return CTO-focused portion
    return {
        "status": "success",
        "cto_dashboard": dashboard.get("cto_dashboard"),
        "health": dashboard.get("health")
    }


@router.get("/health/full")
def get_full_system_health():
    """
    Get detailed system health check.

    Returns:
    - Overall system status (healthy/degraded/unhealthy)
    - Component health status
    - Uptime metrics
    - Action items
    """

    from app.services.health_check_service import HealthCheckService

    health_service = HealthCheckService()

    health = health_service.full_system_health()

    report = health_service.get_health_report(health)

    return {
        "status": "success",
        "health": report
    }


@router.get("/health/quick")
def get_quick_health_status():
    """
    Get quick health status (for monitoring/dashboards).

    Returns: One-line status suitable for dashboard display.
    """

    from app.services.health_check_service import HealthCheckService

    health_service = HealthCheckService()

    health = health_service.full_system_health()

    return {
        "status": health.status,
        "uptime": f"{health.uptime_percent:.1f}%",
        "healthy_components": sum(
            1 for c in health.components
            if c.status == "healthy"
        ),
        "total_components": len(health.components),
        "last_check": health.last_check.isoformat()
    }
