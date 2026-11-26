
from agent.state import AgentState


def test_agent_state_import():
    """Verify AgentState can be imported."""
    assert AgentState is not None


def test_agent_state_is_typeddict():
    """Verify AgentState is a TypedDict."""
    assert hasattr(AgentState, "__annotations__")
    assert AgentState.__total__ is False


def test_agent_state_required_fields_exist():
    """Verify all assignment workflow fields exist."""

    expected_fields = {
        "run_id",
        "run_status",
        "dry_run",
        "memory",
        "raw_jobs",
        "filtered_jobs",
        "scored_jobs",
        "eligible_jobs",
        "applications",
        "application_results",
        "contacts",
        "email_drafts",
        "sent_emails",
        "hr_drip_results",
        "report_html",
        "report_path",
        "errors",
        "warnings",
    }

    actual_fields = set(AgentState.__annotations__.keys())

    assert expected_fields.issubset(actual_fields)


def test_agent_state_supports_initialization():
    """Verify AgentState can hold initial workflow data."""

    state: AgentState = {
        "run_id": 1,
        "run_status": "initialized",
        "dry_run": True,
        "raw_jobs": [],
        "filtered_jobs": [],
        "errors": [],
    }

    assert state["run_id"] == 1
    assert state["run_status"] == "initialized"
    assert state["dry_run"] is True
    assert state["raw_jobs"] == []
    assert state["errors"] == []


def test_agent_state_has_all_28_fields():
    """Verify the expected number of state fields."""

    assert len(AgentState.__annotations__) == 28
