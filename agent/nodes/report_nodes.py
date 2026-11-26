
import logging
from datetime import datetime
from html import escape
from pathlib import Path

from database import db_manager

logger = logging.getLogger(__name__)

REPORT_DIR = Path("reports")


def calculate_duration(started_at, completed_at):
    """Calculate run duration from ISO-formatted timestamps."""

    if not started_at or not completed_at:
        return 0.0

    try:
        start = datetime.fromisoformat(started_at)
        end = datetime.fromisoformat(completed_at)
        return max(0.0, (end - start).total_seconds())
    except (TypeError, ValueError):
        return 0.0


def generate_daily_report(state):
    """Generate a standalone HTML execution report."""

    metrics = {
        "Jobs scraped": state.get("jobs_scraped", 0),
        "Jobs filtered": state.get("jobs_filtered", 0),
        "Jobs scored": state.get("jobs_scored", 0),
        "Applications attempted": state.get("applications_attempted", 0),
        "Application email drafts": len(state.get("email_drafts", [])),
        "Emails sent": state.get("emails_sent", 0),
        "HR follow-up drafts": len(state.get("hr_drip_results", [])),
        "HR drips sent": state.get("hr_drips_sent", 0),
        "Failures": len(state.get("errors", [])),
    }

    metric_rows = "".join(
        f"<tr><td>{escape(str(name))}</td>"
        f"<td>{value}</td></tr>"
        for name, value in metrics.items()
    )

    error_items = "".join(
        f"<li>{escape(str(error))}</li>"
        for error in state.get("errors", [])
    ) or "<li>No errors recorded.</li>"

    warning_items = "".join(
        f"<li>{escape(str(warning))}</li>"
        for warning in state.get("warnings", [])
    ) or "<li>No warnings recorded.</li>"

    duration = calculate_duration(
        state.get("started_at"),
        state.get("completed_at"),
    )

    generated_at = datetime.now().astimezone().isoformat()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Daily Job Agent Report</title>
<style>
body {{
    font-family: Arial, sans-serif;
    margin: 35px;
    color: #222;
}}
h1, h2 {{ color: #183153; }}
table {{
    border-collapse: collapse;
    width: 100%;
    max-width: 750px;
}}
th, td {{
    border: 1px solid #ccc;
    padding: 10px;
    text-align: left;
}}
th {{ background: #edf2f7; }}
</style>
</head>
<body>
<h1>Autonomous AI Job Application Agent</h1>
<h2>Daily Execution Report</h2>
<p>Generated: {escape(generated_at)}</p>
<p>Run ID: {escape(str(state.get("run_id", "N/A")))}</p>
<p>Run status: {escape(str(state.get("run_status", "unknown")))}</p>
<p>Duration: {duration:.2f} seconds</p>

<h2>Execution Metrics</h2>
<table>
<tr><th>Metric</th><th>Value</th></tr>
{metric_rows}
</table>

<h2>Errors</h2>
<ul>{error_items}</ul>

<h2>Warnings</h2>
<ul>{warning_items}</ul>
</body>
</html>
"""


def report_node(state: dict) -> dict:
    """Generate an HTML report and persist daily statistics."""

    errors = list(state.get("errors", []))

    try:
        db_manager.init_db()

        completed_at = state.get("completed_at")
        if not completed_at:
            completed_at = datetime.now().astimezone().isoformat()

        report_state = {
            **state,
            "completed_at": completed_at,
        }

        report_html = generate_daily_report(report_state)

        REPORT_DIR.mkdir(parents=True, exist_ok=True)

        report_date = datetime.now().astimezone().date()
        report_path = REPORT_DIR / (
            f"daily_report_{report_date.isoformat()}.html"
        )

        report_path.write_text(report_html, encoding="utf-8")

        duration = calculate_duration(
            state.get("started_at"),
            completed_at,
        )

        run_id = state.get("run_id")

        # Preserve the foreign key: use only a real run ID.
        if run_id is not None:
            existing_run = db_manager.fetch_one(
                "SELECT id FROM runs WHERE id = ?",
                (run_id,),
            )
            if not existing_run:
                run_id = None

        db_manager.execute_query(
            """
            INSERT INTO daily_stats (
                stat_date,
                run_id,
                jobs_scraped,
                jobs_filtered,
                jobs_scored,
                applications_attempted,
                emails_sent,
                hr_drips_sent,
                failures,
                duration_seconds
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(stat_date) DO UPDATE SET
                run_id = excluded.run_id,
                jobs_scraped = excluded.jobs_scraped,
                jobs_filtered = excluded.jobs_filtered,
                jobs_scored = excluded.jobs_scored,
                applications_attempted = excluded.applications_attempted,
                emails_sent = excluded.emails_sent,
                hr_drips_sent = excluded.hr_drips_sent,
                failures = excluded.failures,
                duration_seconds = excluded.duration_seconds
            """,
            (
                report_date.isoformat(),
                run_id,
                state.get("jobs_scraped", 0),
                state.get("jobs_filtered", 0),
                state.get("jobs_scored", 0),
                state.get("applications_attempted", 0),
                state.get("emails_sent", 0),
                state.get("hr_drips_sent", 0),
                len(errors),
                duration,
            ),
        )

        summary = {
            "report_date": report_date.isoformat(),
            "report_path": str(report_path),
            "duration_seconds": duration,
            "metrics": {
                "jobs_scraped": state.get("jobs_scraped", 0),
                "jobs_filtered": state.get("jobs_filtered", 0),
                "jobs_scored": state.get("jobs_scored", 0),
                "applications_attempted": state.get(
                    "applications_attempted", 0
                ),
                "emails_sent": state.get("emails_sent", 0),
                "hr_drips_sent": state.get("hr_drips_sent", 0),
                "failures": len(errors),
            },
        }

        logger.info("Daily report generated: %s", report_path)

        return {
            "report_html": report_html,
            "report_path": str(report_path),
            "completed_at": completed_at,
            "run_summary": summary,
            "errors": errors,
        }

    except Exception as error:
        logger.exception("Daily report generation failed")
        errors.append(f"Daily report generation failed: {error}")

        return {
            "errors": errors,
        }
