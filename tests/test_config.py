"""Unit tests for unified local + cloud settings loader."""

from config import get_setting, missing_required_settings


def test_get_setting_reads_env(monkeypatch):
    monkeypatch.setenv("CAMPUSPING_TEST_KEY", "  abc123  ")
    assert get_setting("CAMPUSPING_TEST_KEY") == "abc123"


def test_missing_required_settings_detects_missing_and_placeholder(monkeypatch):
    monkeypatch.setenv("KEY_OK", "real_value")
    monkeypatch.setenv("KEY_PLACEHOLDER", "your_gemini_api_key_here")
    monkeypatch.delenv("KEY_MISSING", raising=False)

    missing = missing_required_settings(["KEY_OK", "KEY_PLACEHOLDER", "KEY_MISSING"])
    assert missing == ["KEY_PLACEHOLDER", "KEY_MISSING"]
