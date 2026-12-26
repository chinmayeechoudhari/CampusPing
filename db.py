"""Supabase Auth and database helpers for CampusPing."""

import os
from typing import Any

from dotenv import load_dotenv
from supabase import Client, create_client


def get_supabase_client(access_token: str | None = None) -> Client:
    """Create a Supabase client from .env, optionally authenticated as a user."""
    load_dotenv()
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()
    if not url or url == "your_supabase_url_here" or not key or key == "your_supabase_anon_key_here":
        raise ValueError("Missing SUPABASE_URL or SUPABASE_KEY in .env file.")

    client = create_client(url, key)
    if access_token:
        client.postgrest.auth(access_token)
    return client


def sign_up(email: str, password: str) -> Any:
    """Register a new user with email and password."""
    client = get_supabase_client()
    return client.auth.sign_up({"email": email, "password": password})


def sign_in(email: str, password: str) -> Any:
    """Sign in an existing user and return the auth response."""
    client = get_supabase_client()
    return client.auth.sign_in_with_password({"email": email, "password": password})


def is_approved_staff(client: Any, user_id: str) -> bool:

    res = client.table("staff").select("approved").eq("id", user_id).execute()

    if not res.data:
        return False

    return bool(res.data[0].get("approved"))


def get_student_profile(client: Any, user_id: str) -> dict[str, Any] | None:
    """Fetch the logged-in student's profile, or None if not created yet."""
    res = client.table("students").select("*").eq("id", user_id).execute()
    return res.data[0] if res.data else None


def upsert_student_profile(client: Any, profile: dict[str, Any]) -> dict[str, Any]:
    """Create or update the logged-in student's profile."""
    res = client.table("students").upsert(profile).execute()
    return res.data[0]


def delete_student_profile(client: Any, user_id: str) -> None:
    """Delete the logged-in student's profile row (privacy right to delete)."""
    client.table("students").delete().eq("id", user_id).execute()


def list_published_notices(client: Any) -> list[dict[str, Any]]:
    """Return all published notices ordered newest-first."""
    res = (
        client.table("notices")
        .select("*")
        .eq("status", "published")
        .order("created_at", desc=True)
        .execute()
    )
    return res.data or []


def create_notice(client: Any, notice: dict[str, Any]) -> dict[str, Any]:
    """Insert a new notice (allowed by RLS only for approved staff)."""
    res = client.table("notices").insert(notice).execute()
    return res.data[0]


def get_done_notice_ids(client: Any, student_id: str) -> set[str]:
    """Return the set of notice IDs the student has marked as done."""
    res = (
        client.table("student_notice")
        .select("notice_id")
        .eq("student_id", student_id)
        .eq("done", True)
        .execute()
    )
    return {row["notice_id"] for row in (res.data or [])}


def mark_notice_done(client: Any, student_id: str, notice_id: str, done: bool = True) -> None:
    """Mark a notice as done (or undone) for a student."""
    client.table("student_notice").upsert(
        {"student_id": student_id, "notice_id": notice_id, "done": done}
    ).execute()
