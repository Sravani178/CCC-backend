# CCC Dashboard Backend

FastAPI backend for a CTO-focused engineering productivity dashboard. It fuses GitHub activity, Excel-based biometric attendance, Slack check-ins, historical trends, and AI summaries into frontend-ready dashboard APIs.

## Current Functionality

- GitHub signal collection: commits, issues, pull requests, PR cycle time, review turnaround, stale PRs, commit cadence, and contributors.
- Attendance signal collection: reads the current Excel sheet at `app/storage/attendance/attendance1.xlsx`.
- Dashboard pipeline: GitHub plus attendance, validation, trends, intelligence, AI summary, CTO dashboard, health report, and cache.
- Agent loop: daily Slack check-ins, EOD outcomes, blockers, reminders, no-response closure, consent, and weekly digest.
- Slack integration: report posting and Events API receiver with Slack signature verification.
- Scheduler: optional in-process scheduler for check-ins, reminders, disengagement checks, EOD, and weekly digest.
- Frontend integration: documented API contract in `docs/frontend-api.md`.
- Persistence: SQLAlchemy database storage for dashboard cache, metric history, and agent data.
- Production hardening: request IDs, request timing, security headers, centralized exception responses, dependency injection entrypoints, configurable CORS/repository settings, DB indexes, and CI.

## Requirements Satisfied

- Biometric attendance is supported through Excel for now.
- GitHub activity is collected and converted into trend signals.
- Slack check-ins are supported through API endpoints and Slack Events.
- Historical trend storage is supported.
- CTO dashboard and executive summary are supported.
- Supportive, non-punitive agent behavior is built into the check-in flow.
- Aggregate-first dashboard behavior is supported.
- Opt-in consent is supported for the agent pilot.

## Remaining Gaps

- Live biometric API integration is pending vendor/API details.
- Task tracker integration is pending Jira/Linear/ClickUp/GitHub Projects selection.
- Calendar integration is pending Google/Microsoft calendar access.
- Unified identity mapping is still needed to connect GitHub usernames, Slack IDs, and attendance names reliably.
- Production scheduler should eventually replace the in-process scheduler with cron, APScheduler, Celery Beat, or a cloud scheduler.
- Production deployment with HTTPS is still needed.

## Database

Local default:

```text
DATABASE_URL=sqlite:///./storage/app.db
```

Production PostgreSQL example:

```text
DATABASE_URL=postgresql+psycopg://user:password@host:5432/database
```

Tables are created automatically on FastAPI startup.

The database models include indexes for common dashboard and agent queries:

- Latest dashboard cache lookup
- Repository snapshot history by owner/repo/timestamp
- Engineer/date lookups for check-ins, outcomes, and intent matches
- Pending reminder checks
- Unresolved blocker scans

To import existing JSON development data into the database once:

```powershell
python -m app.storage.migrate_json_to_db
```

## Run Locally

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

```text
http://127.0.0.1:8000/docs
```

Refresh the dashboard:

```text
POST /api/dashboard/refresh
```

Fast frontend load:

```text
GET /api/dashboard/latest
```

## Frontend Readiness

The backend is ready for frontend integration. Use `GET /api/dashboard/latest` for initial page load and `POST /api/dashboard/refresh` for manual refresh. If `API_KEY` is set, the frontend must send:

```text
X-API-Key: <API_KEY>
```

## Production Quality Notes

- Request metadata is added by middleware:
  - `X-Request-ID`
  - `X-Process-Time-Ms`
- Basic security headers are added:
  - `X-Content-Type-Options`
  - `X-Frame-Options`
  - `Referrer-Policy`
- API-key validation is centralized in middleware.
- Unhandled exceptions and validation errors return a consistent error shape.
- Route services are created through FastAPI dependencies in `app/api/dependencies.py`.
- GitHub owner/repo and CORS origins are configurable:

```env
GITHUB_OWNER=ccc-sravani
GITHUB_REPO=ccc-productivity-test
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

CI is defined in `.github/workflows/ci.yml` and runs compile plus pytest.
