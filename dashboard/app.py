
import json
import logging
from pathlib import Path

from flask import Flask, abort, render_template, send_from_directory

from config import settings
from database import db_manager

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIRECTORY = PROJECT_ROOT / "reports"

app = Flask(__name__)


def get_count(table):
    """Return a row count for a fixed, internal table name."""
    allowed_tables = {
        "jobs",
        "applications",
        "emails",
        "hr_contacts",
        "drip_outreach",
        "runs",
    }

    if table not in allowed_tables:
        raise ValueError("Unsupported table")

    row = db_manager.fetch_one(
        f"SELECT COUNT(*) AS total FROM {table}"
    )
    return row["total"] if row else 0


def get_recent_logs(limit=100):
    """Read recent JSON log entries, newest first."""
    log_file = settings.LOG_FILE

    if not log_file.exists():
        return []

    entries = []

    try:
        lines = log_file.read_text(
            encoding="utf-8",
            errors="replace",
        ).splitlines()

        for line in reversed(lines[-limit:]):
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                entries.append({
                    "timestamp": "",
                    "level": "INFO",
                    "logger": "legacy",
                    "message": line,
                })

    except OSError:
        logger.exception("Could not read agent log")

    return entries


@app.route("/")
def overview():
    db_manager.init_db()

    metrics = {
        "jobs": get_count("jobs"),
        "applications": get_count("applications"),
        "email_drafts": db_manager.fetch_one(
            "SELECT COUNT(*) AS total FROM emails WHERE status = 'draft'"
        )["total"],
        "emails_sent": db_manager.fetch_one(
            "SELECT COUNT(*) AS total FROM emails WHERE status = 'sent'"
        )["total"],
        "hr_contacts": get_count("hr_contacts"),
        "hr_drips": get_count("drip_outreach"),
        "runs": get_count("runs"),
    }

    latest_run = db_manager.get_latest_run()

    return render_template(
        "dashboard.html",
        page="overview",
        metrics=metrics,
        latest_run=dict(latest_run) if latest_run else None,
    )


@app.route("/jobs")
def jobs():
    db_manager.init_db()

    rows = db_manager.fetch_all(
        """
        SELECT id, title, company, location, source,
               relevance_score, job_url, discovered_at
        FROM jobs
        ORDER BY relevance_score DESC, discovered_at DESC
        LIMIT 200
        """
    )

    return render_template(
        "dashboard.html",
        page="jobs",
        rows=[dict(row) for row in rows],
    )


@app.route("/emails")
def emails():
    db_manager.init_db()

    application_emails = db_manager.fetch_all(
        """
        SELECT id, job_id, subject, email_type, status,
               created_at, sent_at
        FROM emails
        ORDER BY created_at DESC
        LIMIT 200
        """
    )

    hr_emails = db_manager.fetch_all(
        """
        SELECT id, hr_contact_id, job_id, subject,
               status, created_at, sent_at
        FROM drip_outreach
        ORDER BY created_at DESC
        LIMIT 200
        """
    )

    return render_template(
        "dashboard.html",
        page="emails",
        application_emails=[
            dict(row) for row in application_emails
        ],
        hr_emails=[dict(row) for row in hr_emails],
    )


@app.route("/logs")
def logs():
    return render_template(
        "dashboard.html",
        page="logs",
        entries=get_recent_logs(),
    )


@app.route("/reports")
def reports():
    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)

    report_files = sorted(
        REPORT_DIRECTORY.glob("daily_report_*.html"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    return render_template(
        "dashboard.html",
        page="reports",
        reports=[
            {
                "name": path.name,
                "date": path.stem.replace("daily_report_", ""),
            }
            for path in report_files
        ],
    )


@app.route("/reports/<path:filename>")
def open_report(filename):
    # Only allow the generated daily report filename pattern.
    if not filename.startswith("daily_report_") or not filename.endswith(".html"):
        abort(404)

    return send_from_directory(REPORT_DIRECTORY, filename)


@app.route("/health")
def health():
    return {"status": "ok"}



if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
