"""Offline unit tests for Supabase db.py helpers using a mock client."""

from types import SimpleNamespace

from db import (
    create_notice,
    get_done_notice_ids,
    get_student_profile,
    is_approved_staff,
    list_published_notices,
)


class FakeQuery:
    def __init__(self, rows):
        self._rows = rows

    def select(self, *_args):
        return self

    def eq(self, *_args):
        return self

    def order(self, *_args, **_kwargs):
        return self

    def insert(self, item):
        self._rows = [item]
        return self

    def upsert(self, item):
        self._rows = [item]
        return self

    def execute(self):
        return SimpleNamespace(data=self._rows)


class FakeClient:
    def __init__(self, tables):
        self._tables = tables

    def table(self, name):
        return FakeQuery(self._tables.get(name, []))


def test_is_approved_staff_true_and_false():
    approved_client = FakeClient({"staff": [{"approved": True}]})
    unapproved_client = FakeClient({"staff": [{"approved": False}]})
    empty_client = FakeClient({"staff": []})

    assert is_approved_staff(approved_client, "u1") is True
    assert is_approved_staff(unapproved_client, "u2") is False
    assert is_approved_staff(empty_client, "u3") is False


def test_student_profile_and_notices_helpers():
    client = FakeClient(
        {
            "students": [{"id": "s1", "name": "Aarav", "year": 3, "branch": "AI&DS"}],
            "notices": [{"id": "n1", "title": "Exam Form", "status": "published"}],
            "student_notice": [{"notice_id": "n1"}],
        }
    )
    assert get_student_profile(client, "s1")["name"] == "Aarav"
    assert len(list_published_notices(client)) == 1
    assert get_done_notice_ids(client, "s1") == {"n1"}
    created = create_notice(client, {"title": "Holiday"})
    assert created["title"] == "Holiday"
