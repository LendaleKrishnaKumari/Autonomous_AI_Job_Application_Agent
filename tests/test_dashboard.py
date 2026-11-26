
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
