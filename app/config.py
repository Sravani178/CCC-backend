import os
import json

from dotenv import load_dotenv
from app.exceptions import ConfigurationError
load_dotenv()

GITHUB_TOKEN = os.getenv(
    "GITHUB_TOKEN"
)

SLACK_BOT_TOKEN = os.getenv(
    "SLACK_BOT_TOKEN"
)

SLACK_CHANNEL_ID = os.getenv(
    "SLACK_CHANNEL_ID"
)

SLACK_SIGNING_SECRET = os.getenv(
    "SLACK_SIGNING_SECRET",
    ""
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434"
)

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "gemma2:2b"
)

API_KEY = os.getenv(
    "API_KEY",
    ""
)

GITHUB_OWNER = os.getenv(
    "GITHUB_OWNER",
    "ccc-sravani"
)

GITHUB_REPO = os.getenv(
    "GITHUB_REPO",
    "ccc-productivity-test"
)

GITHUB_DEFAULT_BRANCH = os.getenv(
    "GITHUB_DEFAULT_BRANCH",
    ""
)

GITHUB_METRICS_SINCE_DAYS = int(
    os.getenv(
        "GITHUB_METRICS_SINCE_DAYS",
        "90"
    )
)

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000,http://127.0.0.1:5173,http://localhost:5173,http://localhost:8001"
    ).split(",")
    if origin.strip()
]

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./storage/app.db"
)

DASHBOARD_CACHE_TTL_SECONDS = int(
    os.getenv(
        "DASHBOARD_CACHE_TTL_SECONDS",
        "300"
    )
)

ENABLE_AGENT_SCHEDULER = os.getenv(
    "ENABLE_AGENT_SCHEDULER",
    "false"
).lower() == "true"

SCHEDULER_TIMEZONE = os.getenv(
    "SCHEDULER_TIMEZONE",
    "Asia/Kolkata"
)

DAILY_CHECKIN_TIME = os.getenv(
    "DAILY_CHECKIN_TIME",
    "10:00"
)

EOD_CHECKIN_TIME = os.getenv(
    "EOD_CHECKIN_TIME",
    "17:30"
)

REMINDER_CHECK_TIME = os.getenv(
    "REMINDER_CHECK_TIME",
    "12:00"
)

WEEKLY_DIGEST_DAY = os.getenv(
    "WEEKLY_DIGEST_DAY",
    "friday"
).lower()

TEAM_MEMBERS = json.loads(
    os.getenv(
        "TEAM_MEMBERS_JSON",
        "[]"
    )
)

REQUIRE_AGENT_OPT_IN = os.getenv(
    "REQUIRE_AGENT_OPT_IN",
    "false"
).lower() == "true"

def validate_environment():

    required = {
        "GITHUB_TOKEN": GITHUB_TOKEN,
        "SLACK_BOT_TOKEN": SLACK_BOT_TOKEN,
        "SLACK_CHANNEL_ID": SLACK_CHANNEL_ID
    }

    missing = []

    for key, value in required.items():

        if not value:

            missing.append(
                key
            )

    if missing:

        raise Exception(
            "Missing environment variables: "
            + ", ".join(missing)
        )

def validate_config():

    missing = []

    if not GITHUB_TOKEN:
        missing.append("GITHUB_TOKEN")

    if not SLACK_BOT_TOKEN:
        missing.append("SLACK_BOT_TOKEN")

    if missing:

        raise ConfigurationError(
            f"Missing environment variables: {', '.join(missing)}"
        )
    if not OLLAMA_URL:
        missing.append("OLLAMA_URL")
    if not OLLAMA_MODEL:
        missing.append("OLLAMA_MODEL")

    
