from datetime import date, timedelta

from app.agent.agent_scheduler_service import AgentSchedulerService


def run_daily_checkins_job(
    team_members: list[dict]
) -> list[dict]:
    """
    Scheduler entrypoint for the 10am check-in.
    """

    return AgentSchedulerService().run_daily_checkins(
        team_members
    )


def run_eod_checkins_job(
    team_members: list[dict]
) -> list[dict]:
    """
    Scheduler entrypoint for optional end-of-day check-ins.
    """

    return AgentSchedulerService().run_eod_checkins(
        team_members
    )


def send_pending_reminders_job() -> list[dict]:
    """
    Scheduler entrypoint for one polite no-response reminder.
    """

    return AgentSchedulerService().send_pending_reminders()


def close_no_response_checkins_job() -> dict:
    """
    Scheduler entrypoint for final no-response closure.
    """

    return AgentSchedulerService().close_no_response_checkins()


def send_recommended_disengagement_checkins_job(
    team_members: list[dict]
) -> list[dict]:
    """
    Scheduler entrypoint for supportive disengagement check-ins.
    """

    from app.services.dashboard_service import DashboardService

    dashboard = DashboardService(
        "ccc-sravani",
        "ccc-productivity-test"
    ).get_dashboard()

    recommendations = (
        dashboard
        .get("dashboard", {})
        .get("signals", {})
        .get("disengagement", {})
        .get("recommended_checkins", [])
    )

    return AgentSchedulerService().send_recommended_disengagement_checkins(
        recommendations=recommendations,
        team_members=team_members
    )


def run_weekly_digest_job(
    week_start: date | None = None,
    week_end: date | None = None
) -> dict:
    """
    Scheduler entrypoint for the Friday CTO digest.
    """

    resolved_end = week_end or date.today()

    resolved_start = week_start or (resolved_end - timedelta(days=6))

    return AgentSchedulerService().run_weekly_digest(
        week_start=resolved_start,
        week_end=resolved_end,
        team_snapshots=[],
        attendance_data=[],
        blocker_data=[],
        engagement_data=[],
        ai_summary=""
    )
