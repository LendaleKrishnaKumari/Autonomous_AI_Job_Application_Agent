
import json
import logging
from pathlib import Path

from flask import Flask, abort, render_template, send_from_directory

from config import settings
from database import db_manager
from datetime import datetime

import os

from database.restore_from_supabase import restore_database_from_supabase

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIRECTORY = PROJECT_ROOT / "reports"

app = Flask(__name__)

# Restore the database only when explicitly enabled on Render.
if os.getenv("RESTORE_DATABASE_FROM_SUPABASE", "").lower() == "true":
    restore_database_from_supabase()

# Initialize database schema after restoration.
db_manager.init_db()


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

def get_execution_metrics():
    """Return today's and all-time execution metrics."""

    today = datetime.now().astimezone().date().isoformat()

    row = db_manager.fetch_one(
        """
        SELECT
            COALESCE(SUM(jobs_scraped), 0) AS jobs_scraped_all_time,
            COALESCE(SUM(
                CASE
                    WHEN date(started_at) = ?
                    THEN jobs_scraped
                    ELSE 0
                END
            ), 0) AS jobs_scraped_today,

            SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END)
                AS completed_runs,

            SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END)
                AS failed_runs,

            SUM(CASE WHEN date(started_at) = ? THEN 1 ELSE 0 END)
                AS runs_today

        FROM runs
        """,
        (today, today),
    )

    completed_runs = row["completed_runs"] or 0
    failed_runs = row["failed_runs"] or 0
    finished_runs = completed_runs + failed_runs

    success_rate = (
        (completed_runs / finished_runs) * 100
        if finished_runs else 0.0
    )

    submitted = db_manager.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM applications
        WHERE status IN (
            'applied',
            'assessment',
            'interview',
            'offer',
            'rejected',
            'withdrawn'
        )
        """
    )

    return {
        "jobs_scraped_today": row["jobs_scraped_today"] or 0,
        "jobs_scraped_all_time": row["jobs_scraped_all_time"] or 0,
        "runs_today": row["runs_today"] or 0,
        "completed_runs": completed_runs,
        "failed_runs": failed_runs,
        "pipeline_success_rate": f"{success_rate:.2f}%",
        "submitted_applications": submitted["total"] or 0,
    }

def get_latest_intelligence_stats():
    """Return the latest intelligence statistics from daily_stats."""

    defaults = {
        "eligible_jobs": 0,
        "manual_review_jobs": 0,
        "ineligible_jobs": 0,
        "intelligence_analyzed": 0,
        "average_job_fit_score": 0.0,
    }

    row = db_manager.fetch_one(
        """
        SELECT
            eligible_jobs,
            manual_review_jobs,
            ineligible_jobs,
            intelligence_analyzed,
            average_job_fit_score
        FROM daily_stats
        ORDER BY stat_date DESC, id DESC
        LIMIT 1
        """
    )

    if not row:
        return defaults

    return {
        key: row[key] if row[key] is not None else default
        for key, default in defaults.items()
    }


def get_latest_decision_explanations():
    """Load decision explanations from the latest JSON report."""

    defaults = {
        "generated_at": None,
        "categories": {
            "eligible": {
                "label": "Eligible Jobs",
                "count": 0,
                "jobs": [],
            },
            "manual_review": {
                "label": "Jobs Requiring Manual Review",
                "count": 0,
                "jobs": [],
            },
            "ineligible": {
                "label": "Ineligible Jobs",
                "count": 0,
                "jobs": [],
            },
        },
    }

    try:
        if not REPORT_DIRECTORY.exists():
            return defaults

        report_files = sorted(
            REPORT_DIRECTORY.glob("daily_report_*.json"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )

        if not report_files:
            return defaults

        with report_files[0].open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            return defaults

        categories = data.get("categories", {})
        if not isinstance(categories, dict):
            return defaults

        for key in defaults["categories"]:
            category = categories.get(key, {})

            if not isinstance(category, dict):
                continue

            jobs = category.get("jobs", [])
            if not isinstance(jobs, list):
                jobs = []

            defaults["categories"][key] = {
                "label": category.get(
                    "label",
                    defaults["categories"][key]["label"],
                ),
                "count": len(jobs),
                "jobs": [
                    job for job in jobs if isinstance(job, dict)
                ],
            }

        defaults["generated_at"] = data.get("generated_at")

        return defaults

    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        logger.exception("Could not load decision explanation report")
        return defaults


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

    intelligence_stats = get_latest_intelligence_stats()
    decision_explanations = get_latest_decision_explanations()
    execution_metrics = get_execution_metrics()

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
        "eligible_jobs": intelligence_stats["eligible_jobs"],
        "manual_review_jobs": intelligence_stats["manual_review_jobs"],
        "ineligible_jobs": intelligence_stats["ineligible_jobs"],
        "intelligence_analyzed": intelligence_stats[
            "intelligence_analyzed"
        ],
        "average_job_fit_score": (
            f"{intelligence_stats['average_job_fit_score']:.2f}"
        ),
    }

    latest_report_files = sorted(
        REPORT_DIRECTORY.glob("daily_report_*.html"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )

    latest_report = (
        latest_report_files[0].name
        if latest_report_files
        else None
    )

    latest_run = db_manager.get_latest_run()

    return render_template(
        "dashboard.html",
        page="overview",
        metrics=metrics,
        latest_run=dict(latest_run) if latest_run else None,
        decision_explanations=decision_explanations,
        execution_metrics=execution_metrics,
        latest_report=latest_report,
    )


@app.route("/jobs")
def jobs():
    db_manager.init_db()

    rows = db_manager.fetch_all(
        """
        SELECT
            j.id,
            j.title,
            j.company,
            j.location,
            j.source,
            j.relevance_score,
            j.job_url,
            j.discovered_at,
            a.status AS application_status,
            a.applied_at
        FROM jobs AS j
        LEFT JOIN applications AS a
            ON a.id = (
                SELECT a2.id
                FROM applications AS a2
                WHERE a2.job_id = j.id
                ORDER BY a2.created_at DESC, a2.id DESC
                LIMIT 1
            )
        ORDER BY j.relevance_score DESC, j.discovered_at DESC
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


@app.route("/applications")
def applications():
    """Display application lifecycle records and status history."""
    db_manager.init_db()

    status_rows = db_manager.fetch_all(
        """
        SELECT status, COUNT(*) AS total
        FROM applications
        GROUP BY status
        ORDER BY status
        """
    )

    application_rows = db_manager.fetch_all(
        """
        SELECT
            a.id AS application_id,
            a.job_id,
            a.status,
            a.application_method,
            a.applied_at,
            a.confirmation_reference,
            a.notes,
            a.created_at,
            a.updated_at,
            j.title,
            j.company,
            j.location,
            j.job_url
        FROM applications AS a
        LEFT JOIN jobs AS j ON j.id = a.job_id
        ORDER BY a.updated_at DESC, a.id DESC
        LIMIT 200
        """
    )

    history_rows = db_manager.fetch_all(
        """
        SELECT
            h.id,
            h.application_id,
            a.job_id,
            j.title,
            j.company,
            h.previous_status,
            h.new_status,
            h.notes,
            h.changed_at
        FROM application_status_history AS h
        JOIN applications AS a
            ON a.id = h.application_id
        LEFT JOIN jobs AS j
            ON j.id = a.job_id
        ORDER BY h.changed_at DESC, h.id DESC
        LIMIT 200
        """
    )

    return render_template(
        "dashboard.html",
        page="applications",
        status_counts=[dict(row) for row in status_rows],
        application_rows=[dict(row) for row in application_rows],
        history_rows=[dict(row) for row in history_rows],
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
    """Open only generated daily report files."""

    if (
        not filename.startswith("daily_report_")
        or not filename.endswith(".html")
    ):
        abort(404)

    return send_from_directory(REPORT_DIRECTORY, filename)


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
    )

