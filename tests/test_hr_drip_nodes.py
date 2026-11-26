
from agent.nodes.hr_drip_nodes import (
    create_hr_drip_email,
    hr_drip_node,
)


def test_create_hr_drip_email():
    draft = create_hr_drip_email(
        {"name": "HR Team", "company": "Example"},
        {"title": "Python Developer"},
    )

    assert draft["status"] == "draft"
    assert "Python Developer" in draft["subject"]
    assert "[Your Name]" in draft["body"]


def test_hr_drip_skips_when_no_verified_contacts(monkeypatch):
    from agent.nodes import hr_drip_nodes

    monkeypatch.setattr(
        hr_drip_nodes.db_manager,
        "init_db",
        lambda: None,
    )
    monkeypatch.setattr(
        hr_drip_nodes.db_manager,
        "fetch_all",
        lambda *args: [],
    )

    result = hr_drip_node({"errors": [], "warnings": []})

    assert result["hr_drip_results"] == []
    assert result["hr_drips_sent"] == 0
    assert any("No verified HR contacts" in w for w in result["warnings"])


def test_hr_drip_does_not_send_emails(monkeypatch):
    from agent.nodes import hr_drip_nodes

    monkeypatch.setattr(
        hr_drip_nodes.db_manager,
        "init_db",
        lambda: None,
    )
    monkeypatch.setattr(
        hr_drip_nodes.db_manager,
        "fetch_all",
        lambda *args: [],
    )

    result = hr_drip_node({"errors": [], "warnings": []})

    assert result["hr_drips_sent"] == 0
