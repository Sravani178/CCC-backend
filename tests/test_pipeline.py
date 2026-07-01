import json

from app.services.dashboard_service import DashboardService

OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("=" * 60)
    print("ENGINEERING PRODUCTIVITY PIPELINE")
    print("=" * 60)

    service = DashboardService(
        OWNER,
        REPO
    )

    print("\n[1/3] Building Dashboard...")

    dashboard = service.get_dashboard()

    print("✓ Dashboard generated")

    print("\n[2/3] Posting Slack Report...")

    result = service.post_dashboard_report()

    print("✓ Slack message sent")

    print(
        f"Slack Timestamp : {result['slack']['ts']}"
    )

    print("\n[3/3] Dashboard JSON")

    print("=" * 60)

    print(
        json.dumps(
            dashboard,
            indent=4
        )
    )

    print("=" * 60)

    #
    # Basic Assertions - validate new dashboard format
    #

    assert "repository" in dashboard, "Missing 'repository' in dashboard"
    assert "signals" in dashboard, "Missing 'signals' in dashboard"
    assert "trend" in dashboard, "Missing 'trend' in dashboard"
    assert "ai" in dashboard, "Missing 'ai' in dashboard"
    assert "generated_at" in dashboard, "Missing 'generated_at' in dashboard"

    # Validate signals structure
    signals = dashboard["signals"]
    assert "github" in signals, "Missing 'github' in signals"
    assert "attendance" in signals, "Missing 'attendance' in signals"

    # Validate ai structure
    ai = dashboard["ai"]
    assert "summary" in ai, "Missing 'summary' in ai"
    assert "recommendations" in ai, "Missing 'recommendations' in ai"

    print("\n✓ Dashboard format validation passed")

    print("\nPIPELINE COMPLETED SUCCESSFULLY")


if __name__ == "__main__":
    main()