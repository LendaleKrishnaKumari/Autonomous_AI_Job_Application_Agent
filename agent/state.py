
"""
Shared AgentState for the Autonomous AI Job Application Agent.
"""

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    # Run information
    run_id: int
    run_status: str
    started_at: str
    completed_at: str
    dry_run: bool

    # Memory
    memory: dict[str, Any]
    memory_summary: str

    # Job processing
    raw_jobs: list[dict[str, Any]]
    filtered_jobs: list[dict[str, Any]]
    scored_jobs: list[dict[str, Any]]
    eligible_jobs: list[dict[str, Any]]

    # Applications
    applications: list[dict[str, Any]]
    application_results: list[dict[str, Any]]
    applications_attempted: int

    # Application emails
    email_drafts: list[dict[str, Any]]
    sent_emails: list[dict[str, Any]]
    emails_sent: int

    # HR outreach
    contacts: list[dict[str, Any]]
    hr_drip_results: list[dict[str, Any]]
    hr_drips_sent: int

    # Execution counts
    jobs_scraped: int
    jobs_filtered: int
    jobs_scored: int

    # Reporting
    report_html: str
    report_path: str
    run_summary: dict[str, Any]

    # Errors and warnings
    errors: list[str]
    warnings: list[str]
