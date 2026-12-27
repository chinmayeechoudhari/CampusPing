"""Offline endpoint tests for CampusPing FastAPI backend."""

from types import SimpleNamespace

from fastapi.testclient import TestClient

import api
from extractor import NoticeAudience, NoticeExtraction

client = TestClient(api.app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_extract_blocks_pii():
    res = client.post("/extract", json={"text": "Call 9876543210 for exam details."})
    assert res.status_code == 400
    assert "PII detected" in res.json()["detail"]


def test_extract_success_mocked(monkeypatch):
    def fake_gemini(_text: str) -> NoticeExtraction:
        return NoticeExtraction(
            title="Holiday Notice",
            category="Holiday",
            action="",
            dates=[],
            audience=NoticeAudience(),
            uncertain_audience=False,
            evidence="College closed tomorrow.",
        )

    monkeypatch.setattr(api, "extract_notice_with_gemini", fake_gemini)
    res = client.post("/extract", json={"text": "College closed tomorrow for festival."})
    assert res.status_code == 200
    assert res.json()["title"] == "Holiday Notice"


def test_feed_requires_bearer_token():
    res = client.get("/feed")
    assert res.status_code == 401


def test_feed_returns_filtered_notices(monkeypatch):
    fake_client = SimpleNamespace(
        auth=SimpleNamespace(get_user=lambda _t: SimpleNamespace(user=SimpleNamespace(id="u1")))
    )
    monkeypatch.setattr(api.db, "get_supabase_client", lambda _t: fake_client)
    monkeypatch.setattr(
        api.db,
        "get_student_profile",
        lambda _c, _uid: {"id": "u1", "name": "Aarav", "year": 3, "branch": "AI&DS", "division": "A", "groups": []},
    )
    monkeypatch.setattr(
        api.db,
        "list_published_notices",
        lambda _c: [
            {"id": "n1", "title": "AI&DS Exam", "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []}},
            {"id": "n2", "title": "CSE Lab", "audience": {"years": [2], "branches": ["CSE"], "divisions": [], "groups": []}},
        ],
    )
    monkeypatch.setattr(api.db, "get_done_notice_ids", lambda _c, _uid: {"n1"})

    res = client.get("/feed", headers={"Authorization": "Bearer fake-jwt"})
    assert res.status_code == 200
    data = res.json()
    assert len(data["notices"]) == 1
    assert data["notices"][0]["id"] == "n1"
    assert data["notices"][0]["done"] is True
