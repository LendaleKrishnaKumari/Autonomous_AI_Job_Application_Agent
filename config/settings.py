"""
Central configuration module for Autonomous AI Job Application Agent.

Loads environment variables, defines project configuration,
and provides centralized settings to all project modules.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


# --------------------------------------------------
# AI CONFIGURATION
# --------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")


# --------------------------------------------------
# JOB SEARCH CONFIGURATION
# --------------------------------------------------

JOB_KEYWORDS = [
    keyword.strip()
    for keyword in os.getenv(
        "JOB_KEYWORDS",
        "Python,Machine Learning,AI,Data Analyst"
    ).split(",")
    if keyword.strip()
]

JOB_LOCATION = os.getenv("JOB_LOCATION", "India")

JOB_TYPE = [
    job_type.strip()
    for job_type in os.getenv(
        "JOB_TYPE",
        "Full-time,Internship"
    ).split(",")
    if job_type.strip()
]


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

MAX_APPLY_PER_DAY = int(
    os.getenv("MAX_APPLY_PER_DAY", "5")
)

MIN_RELEVANCE_SCORE = float(
    os.getenv("MIN_RELEVANCE_SCORE", "7.0")
)

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"


# --------------------------------------------------
# EMAIL CONFIGURATION
# --------------------------------------------------

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

REPORT_RECIPIENT_EMAIL = os.getenv(
    "REPORT_RECIPIENT_EMAIL",
    GMAIL_ADDRESS
)

MAX_EMAILS_PER_DAY = int(
    os.getenv("MAX_EMAILS_PER_DAY", "5")
)

EMAIL_DELAY_SECONDS = int(
    os.getenv("EMAIL_DELAY_SECONDS", "20")
)


# --------------------------------------------------
# SCHEDULER CONFIGURATION
# --------------------------------------------------

SCHEDULE_TIME = os.getenv("SCHEDULE_TIME", "09:00")

TIMEZONE = os.getenv("TIMEZONE", "Asia/Kolkata")


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DATABASE_PATH = PROJECT_ROOT / "data" / "job_agent.db"


# --------------------------------------------------
# LOGGING CONFIGURATION
# --------------------------------------------------

LOG_DIRECTORY = PROJECT_ROOT / "logs"

LOG_FILE = LOG_DIRECTORY / "agent.log"


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

def validate_settings():
    """Validate configuration values before execution."""

    errors = []

    if MAX_APPLY_PER_DAY < 0:
        errors.append("MAX_APPLY_PER_DAY cannot be negative.")

    if MAX_EMAILS_PER_DAY < 0:
        errors.append("MAX_EMAILS_PER_DAY cannot be negative.")

    if EMAIL_DELAY_SECONDS < 0:
        errors.append("EMAIL_DELAY_SECONDS cannot be negative.")

    if not 0 <= MIN_RELEVANCE_SCORE <= 10:
        errors.append("MIN_RELEVANCE_SCORE must be between 0 and 10.")

    if errors:
        raise ValueError(
            "Configuration validation failed:\n"
            + "\n".join(errors)
        )

    return True
