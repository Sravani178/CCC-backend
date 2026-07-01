from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.config import (
    DAILY_CHECKIN_TIME,
    ENABLE_AGENT_SCHEDULER,
    EOD_CHECKIN_TIME,
    REMINDER_CHECK_TIME,
    SCHEDULER_TIMEZONE,
    TEAM_MEMBERS,
    WEEKLY_DIGEST_DAY
)
from app.scheduler.jobs import (
    close_no_response_checkins_job,
    run_daily_checkins_job,
    run_eod_checkins_job,
    run_weekly_digest_job,
    send_recommended_disengagement_checkins_job,
    send_pending_reminders_job
)
from app.utils.logger import logger


class AgentSchedulerRuntime:
    """
    Lightweight in-process scheduler for the agentic loop.

    It is disabled unless ENABLE_AGENT_SCHEDULER=true. For larger production
    deployments this can be replaced by APScheduler, Celery Beat, or cron.
    """

    def __init__(self):

        self.enabled = ENABLE_AGENT_SCHEDULER

        self.timezone = ZoneInfo(SCHEDULER_TIMEZONE)

        self._task: asyncio.Task | None = None

        self._stopped = asyncio.Event()

        self._last_run: dict[str, str] = {}

    def start(self) -> None:

        if not self.enabled:

            logger.info(
                "[SchedulerRuntime] Disabled. Set ENABLE_AGENT_SCHEDULER=true to enable."
            )

            return

        if self._task and not self._task.done():

            return

        logger.info(
            "[SchedulerRuntime] Starting in-process agent scheduler"
        )

        self._stopped.clear()

        self._task = asyncio.create_task(
            self._run_loop()
        )

    async def stop(self) -> None:

        if not self._task:

            return

        logger.info(
            "[SchedulerRuntime] Stopping in-process agent scheduler"
        )

        self._stopped.set()

        self._task.cancel()

        try:

            await self._task

        except asyncio.CancelledError:

            pass

    async def _run_loop(self) -> None:

        while not self._stopped.is_set():

            try:

                self._tick()

            except Exception as exc:

                logger.error(
                    f"[SchedulerRuntime] Tick failed: {exc}"
                )

            await asyncio.sleep(60)

    def _tick(self) -> None:

        now = datetime.now(self.timezone)

        self._run_daily_job_once(
            key="daily_checkins",
            configured_time=DAILY_CHECKIN_TIME,
            now=now,
            fn=lambda: run_daily_checkins_job(TEAM_MEMBERS)
        )

        self._run_daily_job_once(
            key="eod_checkins",
            configured_time=EOD_CHECKIN_TIME,
            now=now,
            fn=lambda: run_eod_checkins_job(TEAM_MEMBERS)
        )

        self._run_daily_job_once(
            key="pending_reminders",
            configured_time=REMINDER_CHECK_TIME,
            now=now,
            fn=send_pending_reminders_job
        )

        self._run_daily_job_once(
            key="close_no_responses",
            configured_time=EOD_CHECKIN_TIME,
            now=now,
            fn=close_no_response_checkins_job
        )

        self._run_daily_job_once(
            key="supportive_disengagement_checkins",
            configured_time=REMINDER_CHECK_TIME,
            now=now,
            fn=lambda: send_recommended_disengagement_checkins_job(TEAM_MEMBERS)
        )

        if now.strftime("%A").lower() == WEEKLY_DIGEST_DAY:

            self._run_daily_job_once(
                key="weekly_digest",
                configured_time=EOD_CHECKIN_TIME,
                now=now,
                fn=lambda: run_weekly_digest_job(
                    week_start=date.today() - timedelta(days=6),
                    week_end=date.today()
                )
            )

    def _run_daily_job_once(
        self,
        key: str,
        configured_time: str,
        now: datetime,
        fn
    ) -> None:

        if not self._is_due(
            configured_time,
            now
        ):

            return

        run_key = f"{key}:{now.date().isoformat()}"

        if self._last_run.get(key) == run_key:

            return

        self._last_run[key] = run_key

        if key in {"daily_checkins", "eod_checkins"} and not TEAM_MEMBERS:

            logger.warning(
                f"[SchedulerRuntime] Skipping {key}: TEAM_MEMBERS_JSON is empty"
            )

            return

        logger.info(
            f"[SchedulerRuntime] Running {key}"
        )

        fn()

    @staticmethod
    def _is_due(
        configured_time: str,
        now: datetime
    ) -> bool:

        try:

            hour_text, minute_text = configured_time.split(":", 1)

            hour = int(hour_text)

            minute = int(minute_text)

        except ValueError:

            logger.warning(
                f"[SchedulerRuntime] Invalid configured time: {configured_time}"
            )

            return False

        return now.hour == hour and now.minute == minute


agent_scheduler_runtime = AgentSchedulerRuntime()
