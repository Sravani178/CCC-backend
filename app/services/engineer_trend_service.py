class EngineerTrendService:
    """
    Builds per-engineer trend deltas without ranking engineers.

    The output is intentionally keyed by engineer and ordered alphabetically
    instead of sorted by performance.
    """

    def execute(
        self,
        current_contributors: dict,
        previous_snapshot: dict | None
    ) -> dict:

        previous_contributors = (
            previous_snapshot
            or {}
        ).get("signals", {}).get("github", {}).get("contributors", {})

        engineers = sorted(
            set(current_contributors.keys()).union(previous_contributors.keys())
        )

        result = {}

        for engineer in engineers:

            current = current_contributors.get(engineer, {})

            previous = previous_contributors.get(engineer, {})

            result[engineer] = {
                "commits_delta": current.get("commits", 0) - previous.get("commits", 0),
                "prs_opened_delta": current.get("prs_opened", 0) - previous.get("prs_opened", 0),
                "prs_merged_delta": current.get("prs_merged", 0) - previous.get("prs_merged", 0),
                "issues_opened_delta": current.get("issues_opened", 0) - previous.get("issues_opened", 0),
                "current": current,
                "previous": previous,
                "interpretation": self._interpret(current, previous)
            }

        return {
            "mode": "per_engineer_trends_no_ranking",
            "engineers": result
        }

    @staticmethod
    def _interpret(
        current: dict,
        previous: dict
    ) -> str:

        current_activity = sum(
            current.get(key, 0)
            for key in ["commits", "prs_opened", "prs_merged", "issues_opened"]
        )

        previous_activity = sum(
            previous.get(key, 0)
            for key in ["commits", "prs_opened", "prs_merged", "issues_opened"]
        )

        if not previous and current_activity:

            return "New activity detected in current window."

        if current_activity > previous_activity:

            return "Activity trend increased versus previous snapshot."

        if current_activity < previous_activity:

            return "Activity trend decreased versus previous snapshot; review context before action."

        return "Activity trend is stable."
