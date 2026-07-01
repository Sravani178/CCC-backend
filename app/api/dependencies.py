from __future__ import annotations

from app.agent.agent_scheduler_service import AgentSchedulerService
from app.config import GITHUB_OWNER, GITHUB_REPO
from app.services.dashboard_service import DashboardService
from app.storage.agent_store import AgentStore
from app.storage.dashboard_cache import DashboardCacheStore


def get_dashboard_service() -> DashboardService:
    return DashboardService(
        GITHUB_OWNER,
        GITHUB_REPO
    )


def get_agent_scheduler_service() -> AgentSchedulerService:
    return AgentSchedulerService()


def get_dashboard_cache_store() -> DashboardCacheStore:
    return DashboardCacheStore()


def get_agent_store() -> AgentStore:
    return AgentStore()
