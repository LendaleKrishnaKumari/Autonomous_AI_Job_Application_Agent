
from unittest.mock import patch

from agent.nodes.filter_nodes import filter_jobs_node


def test_filter_node_success():
    scored_jobs = [
        {"title": "Python Developer", "match_score": 85},
        {"title": "AI Engineer", "match_score": 90},
    ]
    filtered_jobs = [scored_jobs[0]]

    with patch(
        "agent.nodes.filter_nodes.filter_jobs",
        return_value=filtered_jobs,
    ) as mock_filter:
        result = filter_jobs_node({"scored_jobs": scored_jobs})

    mock_filter.assert_called_once_with(scored_jobs)
    assert result["filtered_jobs"] == filtered_jobs
    assert result["jobs_filtered"] == 1


def test_filter_node_empty_jobs():
    with patch(
        "agent.nodes.filter_nodes.filter_jobs",
        return_value=[],
    ):
        result = filter_jobs_node({"scored_jobs": []})

    assert result["filtered_jobs"] == []
    assert result["jobs_filtered"] == 0


def test_filter_node_no_eligible_jobs():
    with patch(
        "agent.nodes.filter_nodes.filter_jobs",
        return_value=[],
    ):
        result = filter_jobs_node({
            "scored_jobs": [{"title": "Senior Developer", "match_score": 90}]
        })

    assert any(
        "No jobs passed" in warning
        for warning in result["warnings"]
    )


def test_filter_node_exception():
    with patch(
        "agent.nodes.filter_nodes.filter_jobs",
        side_effect=Exception("Filter error"),
    ):
        result = filter_jobs_node({
            "scored_jobs": [{"title": "Python Developer"}],
            "errors": ["Previous error"],
        })

    assert result["filtered_jobs"] == []
    assert len(result["errors"]) == 2
    assert "Filtering failed: Filter error" in result["errors"][1]
