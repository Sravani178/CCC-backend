from app.llm.gemma_service import GemmaService
from app.models.engineering_models import (
    EngineeringSnapshot,
    GitHubSignal,
    AttendanceSignal,
    TaskSignal,
    InfrastructureSignal
)
from app.models.trend_models import TrendModel
from app.models.intelligence_models import IntelligenceModel
from app.models.engineering_context import EngineeringContext


def main():

    # Create mock GitHub signal
    github_signal = GitHubSignal(
        commits=6,
        merged_prs=1,
        open_prs=1,
        closed_prs=1,
        open_issues=3,
        closed_issues=0,
        engineering_score=61
    )

    # Create mock Attendance signal
    attendance_signal = AttendanceSignal(
        present=True,
        hours=8.5,
        status="Present"
    )

    # Create empty task and infrastructure signals
    task_signal = TaskSignal()
    infrastructure_signal = InfrastructureSignal()

    # Create engineering snapshot
    snapshot = EngineeringSnapshot(
        repository="test-repo",
        owner="test-owner",
        github=github_signal,
        attendance=attendance_signal,
        tasks=task_signal,
        infrastructure=infrastructure_signal
    )

    # Create mock trend
    trend = TrendModel(
        status="Improving",
        score_change=5.0,
        commits_change=2,
        prs_change=1,
        issues_change=-1
    )

    # Create mock intelligence
    intelligence = IntelligenceModel(
        productivity="High",
        risk_level="Low",
        blockers=[],
        observations=["Strong commit activity"]
    )

    # Create engineering context
    context = EngineeringContext(
        snapshot=snapshot,
        trend=trend,
        intelligence=intelligence
    )

    print("=" * 60)
    print("Testing Gemma AI Service")
    print("=" * 60 + "\n")

    print("Generating AI Report...\n")

    service = GemmaService()

    try:

        result = service.analyze(context)

        print(f"✓ AI Report Generated Successfully\n")

        print(f"Summary:")
        print(f"  {result.summary}\n")

        print(f"Recommendations ({len(result.recommendations)}):")

        for i, rec in enumerate(result.recommendations, 1):

            print(f"  {i}. {rec}")

        print(f"\n{'='*60}")
        print(f"✓ AI Service test completed")
        print(f"{'='*60}\n")

    except Exception as e:

        print(f"✗ Error: {e}\n")

        raise


if __name__ == "__main__":

    main()