from app.productivity.metrics import ProductivityEngine


OWNER = "ccc-sravani"

REPO = "ccc-productivity-test"


def main():

    print()

    print("Calculating Productivity Metrics...\n")

    engine = ProductivityEngine(

        OWNER,
        REPO
    )

    metrics = engine.get_metrics()

    print("=" * 50)

    print("ENGINEERING PRODUCTIVITY REPORT")

    print("=" * 50)

    print()

    print(f"Commits         : {metrics['commits']}")

    print(f"Merged PRs      : {metrics['merged_prs']}")

    print(f"Open PRs        : {metrics['open_prs']}")

    print(f"Closed PRs      : {metrics['closed_prs']}")

    print(f"Open Issues     : {metrics['open_issues']}")

    print(f"Closed Issues   : {metrics['closed_issues']}")

    print()

    print(

        f"Engineering Score : {metrics['engineering_score']}/100"

    )


if __name__ == "__main__":

    main()