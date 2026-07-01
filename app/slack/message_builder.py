class SlackMessageBuilder:
    """
    Builds Slack-safe text from dashboard payloads.

    Dashboard generation can return partial data when upstream services are
    degraded. This builder treats missing nested keys as unknown values instead
    of raising KeyError.
    """

    def _get(
        self,
        payload,
        path,
        default="Unknown"
    ):
        """
        Safely read a nested dashboard value.

        Args:
            payload: Dictionary-like dashboard payload.
            path: Sequence of nested keys.
            default: Value returned when a key is missing.

        Returns:
            Nested value or the provided default.
        """

        value = payload

        for key in path:

            if not isinstance(value, dict):

                return default

            if key not in value:

                return default

            value = value[key]

        return value

    def build(
        self,
        dashboard
    ):
        """
        Build the Slack report message.

        Args:
            dashboard: Dashboard dictionary or partial dashboard dictionary.

        Returns:
            Slack-ready plain text message.
        """

        dashboard = dashboard or {}

        repository_name = self._get(
            dashboard,
            ["repository", "name"],
            "Unknown repository"
        )

        engineering_score = self._get(
            dashboard,
            ["signals", "github", "engineering_score"],
            "N/A"
        )

        trend_status = self._get(
            dashboard,
            ["trend", "status"],
            "unknown"
        )

        summary = self._get(
            dashboard,
            ["ai", "summary"],
            "No AI summary available."
        )

        trend_changes = self._get(
            dashboard,
            ["trend", "changes"],
            []
        )

        if not isinstance(
            trend_changes,
            list
        ):

            trend_changes = []

        message = f"""
Engineering Productivity Report

Repository:
{repository_name}

Engineering Score:
{engineering_score}/100

Trend:
{str(trend_status).title()}

Summary:
{summary}
"""

        if trend_changes:

            message += "\nTrend Changes:\n"

            for change in trend_changes:

                message += f"- {change}\n"

        return message
