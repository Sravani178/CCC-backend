class SlackMessageBuilder:

    def build(self, dashboard):

        github = dashboard["signals"]["github"]

        trend = dashboard["trend"]

        message = f"""
📊 Engineering Productivity Report

Repository:
{dashboard["repository"]["name"]}

Engineering Score:
{github["engineering_score"]}/100

Trend:
{trend["status"].title()}

Summary:
{dashboard["ai"]["summary"]}
"""

        if trend["changes"]:

            message += "\nTrend Changes:\n"

            for change in trend["changes"]:

                message += f"• {change}\n"

        return message