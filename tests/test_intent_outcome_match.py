from app.agent.agent_scheduler_service import AgentSchedulerService


def test_intent_outcome_match_aligns_similar_work():

    scheduler = AgentSchedulerService()

    match = scheduler._match_intent_to_outcome(
        engineer="Sam",
        intent={
            "intent": "Finish dashboard API integration",
            "blockers": []
        },
        outcome={
            "outcome": "Completed dashboard API integration",
            "achieved_intent": True,
            "additional_blockers": []
        }
    )

    assert match.matched is True

    assert match.match_score > 0


def test_intent_outcome_match_is_careful_without_intent():

    scheduler = AgentSchedulerService()

    match = scheduler._match_intent_to_outcome(
        engineer="Sam",
        intent=None,
        outcome={
            "outcome": "Resolved a production issue",
            "achieved_intent": False,
            "additional_blockers": []
        }
    )

    assert match.matched is False

    assert "No morning intent" in match.analysis
