from app.models.engineering_context import EngineeringContext


def build_engineering_prompt(
    context: EngineeringContext
) -> str:
    """
    Build the prompt for the Engineering AI.

    The model MUST return valid JSON only.

    Future versions may include:
        - Attendance
        - Sprint metrics
        - Jira
        - Infrastructure health
        - Weekly summaries
    """

    github = context.snapshot.github

    attendance = context.snapshot.attendance

    trend = context.trend

    intelligence = context.intelligence

    return f"""
You are a Senior Engineering Manager AI.

Analyze the engineering productivity information below.

Return ONLY valid JSON.

Do not include markdown.

Do not include explanations.

Do not include triple backticks.

Required JSON format:

{{
    "summary":"string",
    "recommendations":[
        "string",
        "string",
        "string"
    ]
}}

Engineering Information

Repository:
{context.snapshot.repository}

Owner:
{context.snapshot.owner}

--------------------------------

GitHub Activity

Commits:
{github.commits}

Merged Pull Requests:
{github.merged_prs}

Open Pull Requests:
{github.open_prs}

Closed Pull Requests:
{github.closed_prs}

Open Issues:
{github.open_issues}

Closed Issues:
{github.closed_issues}

Engineering Score:
{github.engineering_score}

--------------------------------

Attendance

Present:
{attendance.present}

Working Hours:
{attendance.hours}

Attendance Status:
{attendance.status}

--------------------------------

Trend

Status:
{trend.status}

Changes:

{chr(10).join("- " + change for change in trend.changes)}

--------------------------------

Engineering Intelligence

Productivity:
{intelligence.productivity}

Risk Level:
{intelligence.risk_level}

Blocker Detected:
{intelligence.blocker_detected}

Observations:

{chr(10).join("- " + observation for observation in intelligence.observations)}

--------------------------------

Instructions

1. Produce ONE concise summary.

2. Explain the engineering health.

3. Mention important trends.

4. Mention possible blockers ONLY if blocker_detected is true.

5. Recommendations must be actionable.

6. Return ONLY JSON.

"""