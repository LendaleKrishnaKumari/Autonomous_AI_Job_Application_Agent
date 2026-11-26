
from agent.nodes import report_nodes


def test_generate_daily_report_contains_metrics():
    html = report_nodes.generate_daily_report({
        "run_id": 1,
        "run_status": "completed",
        "jobs_scraped": 100,
        "jobs_filtered": 20,
        "jobs_scored": 100,
        "applications_attempted": 5,
        "email_drafts": [],
        "emails_sent": 0,
        "hr_drip_results": [],
        "hr_drips_sent": 0,
        "errors": [],
        "warnings": [],
    })

    assert "Daily Execution Report" in html
    assert "Jobs scraped" in html
    assert "Applications attempted" in html


def test_report_node_creates_html_and_stats(tmp_path, monkeypatch):
    monkeypatch.setattr(report_nodes, "REPORT_DIR", tmp_path)

    monkeypatch.setattr(
        report_nodes.db_manager,
        "init_db",
        lambda: None,
    )

    monkeypatch.setattr(
        report_nodes.db_manager,
        "fetch_one",
        lambda *args: None,
    )

    saved = {}

    monkeypatch.setattr(
        report_nodes.db_manager,
        "execute_query",
        lambda query, params: saved.update({"params": params}),
    )

    result = report_nodes.report_node({
        "run_id": 999,
        "run_status": "completed",
        "jobs_scraped": 10,
        "jobs_filtered": 5,
        "jobs_scored": 10,
        "applications_attempted": 2,
        "email_drafts": [],
        "emails_sent": 0,
        "hr_drip_results": [],
        "hr_drips_sent": 0,
        "errors": [],
        "warnings": [],
    })

    assert result["report_path"]
    assert result["report_html"]
    assert result["run_summary"]["metrics"]["jobs_scraped"] == 10
    assert tmp_path.exists()
    assert len(list(tmp_path.glob("*.html"))) == 1
    assert "params" in saved
