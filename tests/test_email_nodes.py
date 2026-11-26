
from unittest.mock import patch, MagicMock

from agent.nodes.email_nodes import (
    create_application_email,
    draft_application_emails_node,
)


def test_create_application_email():
    draft = create_application_email({
        "title": "Python Developer",
        "company": "ABC Technologies",
    })

    assert draft["subject"] == "Application for Python Developer"
    assert "ABC Technologies" in draft["body"]
    assert draft["status"] == "draft"


def test_email_node_creates_draft():
    job = {
        "job_hash": "email001",
        "title": "Python Developer",
        "company": "ABC Technologies",
    }

    application = {
        "job_id": 101,
        "job_hash": "email001",
        "job": job,
        "status": "dry_run",
    }

    with patch("agent.nodes.email_nodes.db_manager") as db:
        db.fetch_one.return_value = None

        result = draft_application_emails_node({
            "filtered_jobs": [job],
            "application_results": [application],
        })

    assert len(result["email_drafts"]) == 1
    assert result["email_drafts"][0]["job_id"] == 101
    db.execute_query.assert_called_once()


def test_email_node_skips_existing_draft():
    application = {
        "job_id": 102,
        "status": "dry_run",
        "job": {"title": "AI Engineer"},
    }

    with patch("agent.nodes.email_nodes.db_manager") as db:
        db.fetch_one.return_value = {"id": 5}

        result = draft_application_emails_node({
            "application_results": [application],
        })

    assert result["email_drafts"] == []
    db.execute_query.assert_not_called()


def test_email_node_does_not_send_emails():
    with patch("agent.nodes.email_nodes.db_manager"):
        result = draft_application_emails_node({
            "application_results": [],
        })

    assert result["emails_sent"] == 0
    assert any(
        "drafts only" in warning
        for warning in result["warnings"]
    )


def test_email_node_handles_database_error():
    with patch("agent.nodes.email_nodes.db_manager") as db:
        db.init_db.side_effect = Exception("Database unavailable")

        result = draft_application_emails_node({
            "application_results": [],
        })

    assert result["email_drafts"] == []
    assert any(
        "Email drafting failed" in error
        for error in result["errors"]
    )
