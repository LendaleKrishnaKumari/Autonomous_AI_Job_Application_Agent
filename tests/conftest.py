import pytest
from config import settings


@pytest.fixture(autouse=True)
def disable_live_gemini_for_all_tests(monkeypatch):
    """Prevent automated tests from making real Gemini API calls."""
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
