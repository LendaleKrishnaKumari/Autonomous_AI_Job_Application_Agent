
from unittest.mock import patch, MagicMock

from agent.nodes.application_nodes import apply_jobs_node


def test_application_node_dry_run():
    job = {
        "job_hash": "hash001",
        "title": "Python Developer",
    }

    with patch("agent.nodes.application_nodes.db_manager") as db:
        db.insert_job.return_value = 101
        db.get_application_by_job_id.return_value = None
        db.create_application.return_value = 201

        result = apply_jobs_node({
            "filtered_jobs": [job],
            "dry_run": True,
        })

    assert result["applications_attempted"] == 1
    assert result["applications"][0]["status"] == "dry_run"
    db.create_application.assert_called_once()


def test_application_node_skips_duplicate():
    job = {"job_hash": "hash002", "title": "AI Engineer"}

    existing_job = {"id": 102}
    existing_application = {"id": 202, "status": "dry_run"}

    with patch("agent.nodes.application_nodes.db_manager") as db:
        db.insert_job.return_value = None
        db.get_job_by_hash.return_value = existing_job
        db.get_application_by_job_id.return_value = existing_application

        result = apply_jobs_node({
            "filtered_jobs": [job],
            "dry_run": True,
        })

    assert result["applications_attempted"] == 0
    assert result["applications"][0]["status"] == "duplicate_skipped"
    db.create_application.assert_not_called()


def test_application_node_blocks_live_submission():
    with patch("agent.nodes.application_nodes.db_manager") as db:
        result = apply_jobs_node({
            "filtered_jobs": [
                {"job_hash": "hash003", "title": "Developer"}
            ],
            "dry_run": False,
        })

    assert result["applications_attempted"] == 0
    assert result["applications"] == []
    assert any(
        "not implemented" in warning
        for warning in result["warnings"]
    )
    db.create_application.assert_not_called()


def test_application_node_handles_missing_hash():
    with patch("agent.nodes.application_nodes.db_manager"):
        result = apply_jobs_node({
            "filtered_jobs": [{"title": "Developer"}],
            "dry_run": True,
        })

    assert result["applications_attempted"] == 0
    assert any(
        "without job_hash" in error
        for error in result["errors"]
    )
