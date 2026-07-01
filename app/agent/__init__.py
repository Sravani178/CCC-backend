"""
Agent module - Proactive agentic LLM system.

Components:
- slack_agent_service: Daily check-ins and response parsing
- engagement_detection_service: Disengagement monitoring
- blocker_escalation_service: Blocker detection and escalation
- weekly_digest_service: Friday digest generation
- agent_scheduler_service: Master orchestrator

Architecture:
The agentic loop runs proactively:

10am Daily:
  - Send check-in DMs (slack_agent_service)
  - Parse responses as they arrive
  - Detect blockers (blocker_escalation_service)
  - Flag CTO dashboard if needed

Continuously:
  - Monitor engagement (engagement_detection_service)
  - Send supportive check-ins if disengagement detected
  - Track response rates and sentiment

Friday:
  - Compile weekly digest (weekly_digest_service)
  - Send to CTO with observations

All coordinated by: agent_scheduler_service
"""

from app.agent.slack_agent_service import SlackAgentService
from app.agent.engagement_detection_service import EngagementDetectionService
from app.agent.blocker_escalation_service import BlockerEscalationService
from app.agent.weekly_digest_service import WeeklyDigestGenerator
from app.agent.agent_scheduler_service import AgentSchedulerService

__all__ = [
    "SlackAgentService",
    "EngagementDetectionService",
    "BlockerEscalationService",
    "WeeklyDigestGenerator",
    "AgentSchedulerService",
]
