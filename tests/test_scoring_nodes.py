
from unittest.mock import patch

from agent.nodes.scoring_nodes import score_jobs_node


def test_scoring_node_success():
    raw_jobs = [
        {"title": "Python Developer"},
        {"title": "AI Engineer"},
    ]

    scored_jobs = [
        {"title": "AI Engineer", "match_score": 90},
        {"title": "Python Developer", "match_score": 80},
    ]

    with patch(
        "agent.nodes.scoring_nodes.rank_jobs",
        return_value=scored_jobs,
    ) as mock_rank:
        result = score_jobs_node({"raw_jobs": raw_jobs})

    mock_rank.assert_called_once_with(raw_jobs)
    assert result["scored_jobs"] == scored_jobs
    assert result["jobs_scored"] == 2
    assert result["warnings"] == []


def test_scoring_node_empty_jobs():
    with patch(
        "agent.nodes.scoring_nodes.rank_jobs",
        return_value=[],
    ):
        result = score_jobs_node({"raw_jobs": []})

    assert result["scored_jobs"] == []
    assert result["jobs_scored"] == 0
    assert result["warnings"] == []


def test_scoring_node_no_scored_jobs():
    with patch(
        "agent.nodes.scoring_nodes.rank_jobs",
        return_value=[],
    ):
        result = score_jobs_node({
            "raw_jobs": [{"title": "Python Developer"}]
        })

    assert result["scored_jobs"] == []
    assert result["jobs_scored"] == 0
    assert any(
        "No jobs were successfully scored" in warning
        for warning in result["warnings"]
    )


def test_scoring_node_exception():
    with patch(
        "agent.nodes.scoring_nodes.rank_jobs",
        side_effect=Exception("Scoring error"),
    ):
        result = score_jobs_node({
            "raw_jobs": [{"title": "Python Developer"}],
            "errors": ["Previous error"],
        })

    assert result["scored_jobs"] == []
    assert result["jobs_scored"] == 0
    assert len(result["errors"]) == 2
    assert "Scoring failed: Scoring error" in result["errors"][1]


def test_scoring_node_preserves_existing_warnings():
    with patch(
        "agent.nodes.scoring_nodes.rank_jobs",
        return_value=[{"title": "Python Developer", "match_score": 80}],
    ):
        result = score_jobs_node({
            "raw_jobs": [{"title": "Python Developer"}],
            "warnings": ["Previous warning"],
        })

    assert result["warnings"] == ["Previous warning"]
    assert result["jobs_scored"] == 1
