import json
import pytest

from dashboard import app as dashboard_module
from database import db_manager


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "dashboard_test.db"
    monkeypatch.setattr(db_manager, "DATABASE_PATH", test_db)

    report_dir = tmp_path / "reports"
    report_dir.mkdir()
    monkeypatch.setattr(
        dashboard_module,
        "REPORT_DIRECTORY",
        report_dir,
    )

    log_file = tmp_path / "agent.log"
    log_file.write_text(
        '{"timestamp":"2026-11-26","level":"INFO",'
        '"logger":"test","message":"Dashboard test log"}\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        dashboard_module.settings,
        "LOG_FILE",
        log_file,
    )

    db_manager.init_db()

    dashboard_module.app.config["TESTING"] = True

    with dashboard_module.app.test_client() as test_client:
        yield test_client


def test_dashboard_overview(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Overview" in response.data


def test_dashboard_jobs(client):
    response = client.get("/jobs")
    assert response.status_code == 200
    assert b"Stored Jobs" in response.data


def test_dashboard_emails(client):
    response = client.get("/emails")
    assert response.status_code == 200
    assert b"Application Email Records" in response.data


def test_dashboard_logs(client):
    response = client.get("/logs")
    assert response.status_code == 200
    assert b"Dashboard test log" in response.data


def test_dashboard_reports_empty(client):
    response = client.get("/reports")
    assert response.status_code == 200
    assert b"No daily reports generated yet" in response.data


def test_dashboard_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_dashboard_opens_existing_report(client, tmp_path, monkeypatch):
    report_dir = dashboard_module.REPORT_DIRECTORY
    report_file = report_dir / "daily_report_2026-11-26.html"
    report_file.write_text("<h1>Test report</h1>", encoding="utf-8")

    response = client.get("/reports/daily_report_2026-11-26.html")
    assert response.status_code == 200
    assert b"Test report" in response.data


def test_dashboard_rejects_unexpected_report_filename(client):
    response = client.get("/reports/unexpected.html")
    assert response.status_code == 404


def test_dashboard_displays_intelligence_metrics(client):
    db_manager.execute_query(
        """
        INSERT INTO daily_stats (
            stat_date,
            eligible_jobs,
            manual_review_jobs,
            ineligible_jobs,
            intelligence_analyzed,
            average_job_fit_score
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("2026-11-26", 12, 3, 5, 20, 78.5),
    )

    response = client.get("/")

    assert response.status_code == 200

    # Verify intelligence metric labels.
    assert b"Eligible Jobs" in response.data
    assert b"Manual Review Jobs" in response.data
    assert b"Ineligible Jobs" in response.data
    assert b"Intelligence Analyzed" in response.data
    assert b"Average Job Fit Score" in response.data

    # Verify actual database values.
    assert b"12" in response.data
    assert b"3" in response.data
    assert b"5" in response.data
    assert b"20" in response.data
    assert b"78.50" in response.data


def test_dashboard_intelligence_metrics_default_to_zero(client):
    response = client.get("/")

    assert response.status_code == 200

    assert b"Eligible Jobs" in response.data
    assert b"Manual Review Jobs" in response.data
    assert b"Ineligible Jobs" in response.data
    assert b"Intelligence Analyzed" in response.data
    assert b"Average Job Fit Score" in response.data

    assert b"0.00" in response.data



def test_dashboard_displays_decision_explanations(
    client,
    tmp_path,
    monkeypatch,
):
    report_dir = dashboard_module.REPORT_DIRECTORY

    report_data = {
        "generated_at": "2026-11-26T20:00:00+05:30",
        "categories": {
            "eligible": {
                "label": "Eligible Jobs",
                "count": 1,
                "jobs": [
                    {
                        "title": "Python Developer",
                        "company": "ABC Technologies",
                        "location": "India",
                        "job_url": "https://example.com/job",
                        "eligibility_status": "Eligible",
                        "job_fit_score": 85,
                        "decision_explanation": {
                            "status": "Eligible",
                            "summary": "Candidate meets the requirements.",
                            "evidence_found": ["India location"],
                            "missing_evidence": [],
                            "recommended_actions": [
                                "Verify job details"
                            ],
                        },
                        "intelligence_error": None,
                    }
                ],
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

    json_path = report_dir / "daily_report_2026-11-26.json"
    json_path.write_text(
        json.dumps(report_data),
        encoding="utf-8",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Decision Explanations" in response.data
    assert b"Python Developer" in response.data
    assert b"ABC Technologies" in response.data
    assert b"Candidate meets the requirements." in response.data
    assert b"India location" in response.data
    assert b"Verify job details" in response.data


def test_dashboard_handles_missing_decision_explanation_file(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Decision Explanations" in response.data
    assert b"No jobs in this category." in response.data


def test_dashboard_escapes_decision_explanation_html(
    client,
    tmp_path,
):
    report_data = {
        "generated_at": "2026-11-26T20:00:00+05:30",
        "categories": {
            "eligible": {
                "label": "Eligible Jobs",
                "count": 1,
                "jobs": [
                    {
                        "title": "<script>alert('xss')</script>",
                        "company": "Test Company",
                        "location": "India",
                        "job_url": "",
                        "eligibility_status": "Eligible",
                        "job_fit_score": 80,
                        "decision_explanation": {
                            "status": "Eligible",
                            "summary": "<script>alert('xss')</script>",
                            "evidence_found": [],
                            "missing_evidence": [],
                            "recommended_actions": [],
                        },
                        "intelligence_error": None,
                    }
                ],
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

    json_path = (
        dashboard_module.REPORT_DIRECTORY
        / "daily_report_2026-11-26.json"
    )
    json_path.write_text(
        json.dumps(report_data),
        encoding="utf-8",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"<script>alert('xss')</script>" not in response.data
    assert b"&lt;script&gt;" in response.data


from uuid import uuid4


def create_dashboard_test_job(title, company):
    """Create a test job and return its database ID."""
    job_hash = str(uuid4())

    return db_manager.insert_job({
        "job_hash": job_hash,
        "title": title,
        "company": company,
        "location": "India",
        "job_url": "https://example.com/job",
        "source": "dashboard_test",
        "description": "Test job description",
        "employment_type": "Full-time",
        "salary": None,
    })


def test_dashboard_applications_empty(client):
    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Application Lifecycle Management" in response.data
    assert b"No application records found." in response.data
    assert b"No status history available." in response.data


def test_dashboard_displays_application_records(client):
    job_id = create_dashboard_test_job(
        "Python Developer",
        "ABC Technologies",
    )

    db_manager.create_application(
        job_id,
        status="prepared",
        method="manual",
        notes="Ready for application",
    )

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Python Developer" in response.data
    assert b"ABC Technologies" in response.data
    assert b"prepared" in response.data
    assert b"manual" in response.data


def test_dashboard_displays_application_status_history(client):
    job_id = create_dashboard_test_job(
        "AI Engineer",
        "XYZ Technologies",
    )

    db_manager.create_application(
        job_id,
        status="prepared",
        method="manual",
    )

    transitioned = db_manager.transition_application_status(
        job_id,
        "applied",
        notes="Application status updated manually",
    )

    assert transitioned is True

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"AI Engineer" in response.data
    assert b"XYZ Technologies" in response.data
    assert b"prepared" in response.data
    assert b"applied" in response.data
    assert b"Application status updated manually" in response.data


def test_dashboard_labels_dry_run_as_not_submitted(client):
    job_id = create_dashboard_test_job(
        "Python ML Engineer",
        "Test AI Company",
    )

    db_manager.create_application(
        job_id,
        status="dry_run",
        method="dry_run",
        notes="Planned application only",
    )

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Dry Run" in response.data
    assert b"Not Submitted" in response.data
    assert b"Planned application only" not in response.data


from uuid import uuid4


def create_dashboard_test_job(title, company):
    """Create a test job and return its database ID."""
    job_hash = str(uuid4())

    return db_manager.insert_job({
        "job_hash": job_hash,
        "title": title,
        "company": company,
        "location": "India",
        "job_url": "https://example.com/job",
        "source": "dashboard_test",
        "description": "Test job description",
        "employment_type": "Full-time",
        "salary": None,
    })


def test_dashboard_applications_empty(client):
    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Application Lifecycle Management" in response.data
    assert b"No application records found." in response.data
    assert b"No status history available." in response.data


def test_dashboard_displays_application_records(client):
    job_id = create_dashboard_test_job(
        "Python Developer",
        "ABC Technologies",
    )

    db_manager.create_application(
        job_id,
        status="prepared",
        method="manual",
        notes="Ready for application",
    )

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Python Developer" in response.data
    assert b"ABC Technologies" in response.data
    assert b"prepared" in response.data
    assert b"manual" in response.data


def test_dashboard_displays_application_status_history(client):
    job_id = create_dashboard_test_job(
        "AI Engineer",
        "XYZ Technologies",
    )

    db_manager.create_application(
        job_id,
        status="prepared",
        method="manual",
    )

    transitioned = db_manager.transition_application_status(
        job_id,
        "applied",
        notes="Application status updated manually",
    )

    assert transitioned is True

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"AI Engineer" in response.data
    assert b"XYZ Technologies" in response.data
    assert b"prepared" in response.data
    assert b"applied" in response.data
    assert b"Application status updated manually" in response.data


def test_dashboard_labels_dry_run_as_not_submitted(client):
    job_id = create_dashboard_test_job(
        "Python ML Engineer",
        "Test AI Company",
    )

    db_manager.create_application(
        job_id,
        status="dry_run",
        method="dry_run",
        notes="Planned application only",
    )

    response = client.get("/applications")

    assert response.status_code == 200
    assert b"Dry Run" in response.data
    assert b"Not Submitted" in response.data
    assert b"Planned application only" not in response.data



def test_dashboard_execution_performance_metrics(client):
    from datetime import datetime, timedelta

    today = datetime.now().astimezone().date().isoformat()
    yesterday = (
        datetime.now().astimezone().date() - timedelta(days=1)
    ).isoformat()

    db_manager.execute_query(
        """
        INSERT INTO runs (
            started_at, completed_at, status, jobs_scraped
        )
        VALUES (?, ?, ?, ?)
        """,
        (f"{today} 09:00:00", f"{today} 09:05:00", "completed", 100),
    )

    db_manager.execute_query(
        """
        INSERT INTO runs (
            started_at, completed_at, status, jobs_scraped
        )
        VALUES (?, ?, ?, ?)
        """,
        (f"{yesterday} 09:00:00", f"{yesterday} 09:05:00", "failed", 50),
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Execution Performance" in response.data
    assert b"Jobs Scraped Today" in response.data
    assert b"Jobs Scraped All Time" in response.data
    assert b"100" in response.data
    assert b"150" in response.data
    assert b"50.00%" in response.data


def test_dashboard_submitted_applications_excludes_dry_run(client):
    job_id = create_dashboard_test_job(
        "Python Developer",
        "Test Company",
    )

    db_manager.create_application(
        job_id,
        status="dry_run",
        method="dry_run",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Submitted Applications" in response.data
    assert b"Excludes dry-run applications." in response.data
    assert b"0" in response.data


def test_dashboard_jobs_displays_application_columns(client):
    job_id = create_dashboard_test_job(
        "Machine Learning Engineer",
        "Test AI Company",
    )

    db_manager.create_application(
        job_id,
        status="dry_run",
        method="dry_run",
    )

    response = client.get("/jobs")

    assert response.status_code == 200
    assert b"Application Status" in response.data
    assert b"Applied Date" in response.data
    assert b"Dry Run - Not Submitted" in response.data


def test_dashboard_embeds_latest_daily_report(client):
    report_file = (
        dashboard_module.REPORT_DIRECTORY
        / "daily_report_2026-11-30.html"
    )
    report_file.write_text(
        "<html><body><h1>Dashboard Report Test</h1></body></html>",
        encoding="utf-8",
    )

    response = client.get("/")

    assert response.status_code == 200
    assert b"Latest Daily HTML Report" in response.data
    assert b"daily_report_2026-11-30.html" in response.data
    assert b"iframe" in response.data
