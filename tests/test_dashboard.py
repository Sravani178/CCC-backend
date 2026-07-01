import json

from app.services.dashboard_service import DashboardService


OWNER = "ccc-sravani"
REPO = "ccc-productivity-test"


def main():

    print("\n" + "="*60)
    print("Building Engineering Dashboard...")
    print("="*60 + "\n")

    try:

        # Initialize dashboard service
        service = DashboardService(
            OWNER,
            REPO
        )

        # Generate dashboard with full pipeline
        dashboard = service.get_dashboard()

        # Display results
        print(json.dumps(
            dashboard,
            indent=4
        ))

        # Validate dashboard structure
        assert "repository" in dashboard
        assert "signals" in dashboard
        assert "trend" in dashboard
        assert "ai" in dashboard
        assert "generated_at" in dashboard

        # Validate signals structure
        signals = dashboard["signals"]
        assert "github" in signals
        assert "attendance" in signals

        print("\n" + "="*60)
        print("✅ Dashboard generated successfully!")
        print("="*60 + "\n")

    except Exception as e:

        print(f"\n❌ Error: {e}\n")

        raise


if __name__ == "__main__":

    main()