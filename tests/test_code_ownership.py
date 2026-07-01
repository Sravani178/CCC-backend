from app.services.code_ownership_service import CodeOwnershipService


def test_code_ownership_fallback_suggests_helper():

    service = CodeOwnershipService()

    helper, reason = service.suggest_helper(
        "Blocked by api authentication issue"
    )

    assert helper == "alex"

    assert "api" in reason.lower()
