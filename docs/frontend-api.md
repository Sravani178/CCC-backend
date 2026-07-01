# Frontend API Contract

Base URL for local development:

```text
http://localhost:8000
```

Repository and frontend origins are configurable:

```text
GITHUB_OWNER=ccc-sravani
GITHUB_REPO=ccc-productivity-test
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

If `API_KEY` is set in `.env`, send it with protected requests:

```text
X-API-Key: <API_KEY>
```

If `API_KEY` is empty, auth is disabled for local development.

Every response includes request metadata headers:

```text
X-Request-ID: <correlation id>
X-Process-Time-Ms: <duration>
```

Slack Events use Slack's signing secret instead of `X-API-Key`, so
`/api/slack/events` remains public to Slack but rejects invalid Slack
signatures.

## Persistence

The backend now uses SQLAlchemy persistence by default.

Local development defaults to SQLite:

```text
DATABASE_URL=sqlite:///./storage/app.db
```

For production PostgreSQL, set:

```text
DATABASE_URL=postgresql+psycopg://user:password@host:5432/database
```

Tables are created automatically on FastAPI startup. Existing JSON development
data can be imported once with:

```powershell
python -m app.storage.migrate_json_to_db
```

Database-backed data includes:

- Dashboard cache
- Historical metric snapshots
- Agent check-ins
- EOD outcomes
- Blockers
- Intent/outcome matches
- Sent check-in state
- Agent opt-in consent

## Dashboard

### `GET /api/dashboard`

Returns the full dashboard. Uses the cache when it is still fresh.

Query params:

```text
refresh=false
```

Use `refresh=true` only when the user explicitly refreshes, because this can call GitHub and Ollama.

Response shape:

```json
{
  "dashboard": {
    "repository": {},
    "signals": {
      "github": {},
      "attendance": {},
      "tasks": {},
      "infrastructure": {},
      "agent": {},
      "disengagement": {}
    },
    "engineer_trends": {},
    "trend": {},
    "ai": {},
    "generated_at": "string"
  },
  "cto_dashboard": {
    "team_health": {},
    "executive_summary": {},
    "alerts": [],
    "recommendations": [],
    "blocker_status": {},
    "trends": {},
    "ai_insights": {},
    "quick_actions": [],
    "agent_loop": {}
  },
  "health": {},
  "generated_at": "string",
  "cache": {
    "hit": true,
    "ttl_seconds": 300
  }
}
```

### `POST /api/dashboard/refresh`

Forces the full pipeline:

```text
GitHub -> Attendance Excel -> Trend -> Intelligence -> Ollama/Gemma -> CTO dashboard -> Health -> Cache
```

Use for a refresh button or scheduled backend refresh.

### `GET /api/dashboard/latest`

Returns the latest cached dashboard without running the expensive pipeline.

Use this for initial frontend page load.

Response when cache exists:

```json
{
  "status": "success",
  "cached_at": "string",
  "dashboard": {}
}
```

Response before first refresh:

```json
{
  "status": "empty",
  "message": "No dashboard cache is available yet. Run /api/dashboard/refresh first."
}
```

### `GET /api/cto/dashboard`

Returns the CTO-focused dashboard and health report.

Uses the dashboard cache when fresh.

## Health

### `GET /api/health`

Simple liveness check.

### `GET /api/health/quick`

Small status object for a header badge.

### `GET /api/health/full`

Detailed component status for an admin/debug screen.

## Agent Check-Ins

### `POST /api/agent/checkins/daily`

Sends morning check-ins.

Body:

```json
{
  "team_members": [
    {
      "slack_id": "U0123456789",
      "name": "Engineer Name"
    }
  ]
}
```

### `POST /api/agent/checkins/eod`

Sends end-of-day check-ins.

Body is the same as daily check-ins.

### `POST /api/agent/checkins/response`

Stores a morning check-in response and detects blockers.

Body:

```json
{
  "engineer": "Engineer Name",
  "response": "Today I am working on the dashboard. I am blocked by API access."
}
```

### `POST /api/agent/checkins/outcome`

Stores an EOD response and compares it with the morning intent.

Body:

```json
{
  "engineer": "Engineer Name",
  "response": "I completed the dashboard API integration."
}
```

### `POST /api/agent/checkins/reminders`

Sends one polite reminder for unanswered morning check-ins.

### `POST /api/agent/checkins/close-no-response`

Closes unanswered check-ins after a reminder was already sent.

### `GET /api/agent/checkins/history`

Returns stored intents, outcomes, blockers, and intent/outcome matches.

### `POST /api/agent/consent`

Opts an engineer in or out of the agent pilot.

Body:

```json
{
  "engineer": "Engineer Name",
  "slack_id": "U0123456789",
  "opted_in": true
}
```

### `GET /api/agent/consent`

Returns current opt-in records.

### `GET /api/agent/status`

Returns agent component status, storage counts, and guardrails.

If `REQUIRE_AGENT_OPT_IN=true`, daily/EOD/supportive check-ins are only sent
to opted-in engineers.

## Weekly Digest

### `POST /api/agent/digest/weekly`

Generates a CTO weekly digest using stored dashboard history, Excel attendance, blockers, and intent/outcome data.

Body:

```json
{
  "week_start": "2026-06-24",
  "week_end": "2026-06-30"
}
```

## Slack

### `POST /api/slack/report`

Builds the dashboard and posts a Slack report to `SLACK_CHANNEL_ID`.

Use carefully in the UI because it sends a real Slack message.

### `POST /api/slack/events`

Slack Events API receiver.

Configure this URL in Slack:

```text
https://<your-backend-host>/api/slack/events
```

Required `.env` value:

```text
SLACK_SIGNING_SECRET=<Slack app signing secret>
```

Behavior:

- Handles Slack `url_verification`.
- Ignores bot messages.
- Stores normal DM messages as morning check-in responses.
- Stores messages prefixed with `eod:` or `outcome:` as end-of-day outcomes.

Example Slack DM:

```text
Working on dashboard integration. Blocked by API access.
```

Example EOD Slack DM:

```text
eod: Completed dashboard integration, API access is resolved.
```

## Scheduler

The backend includes an optional in-process scheduler. It is disabled by
default for local/frontend development.

Enable it in `.env`:

```text
ENABLE_AGENT_SCHEDULER=true
TEAM_MEMBERS_JSON=[{"slack_id":"U0123456789","name":"Engineer Name"}]
REQUIRE_AGENT_OPT_IN=true
SCHEDULER_TIMEZONE=Asia/Kolkata
DAILY_CHECKIN_TIME=10:00
REMINDER_CHECK_TIME=12:00
EOD_CHECKIN_TIME=17:30
WEEKLY_DIGEST_DAY=friday
```

Scheduled jobs:

- Daily morning check-ins at `DAILY_CHECKIN_TIME`
- One reminder at `REMINDER_CHECK_TIME`
- Supportive disengagement check-ins at `REMINDER_CHECK_TIME` when recommended
- EOD check-ins at `EOD_CHECKIN_TIME`
- Final no-response closure at `EOD_CHECKIN_TIME`
- Weekly digest on `WEEKLY_DIGEST_DAY`

For larger production deployments, replace the in-process scheduler with
APScheduler, Celery Beat, cron, or a cloud scheduler using
`app/scheduler/jobs.py` as the stable entrypoint.
