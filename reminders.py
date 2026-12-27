"""Telegram bot helpers and daily Asia/Kolkata reminder job for CampusPing."""

from datetime import date, datetime
import os
from typing import Any
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
import requests
from supabase import create_client

from matching import matches_notice

IST = ZoneInfo("Asia/Kolkata")
REMINDER_DAYS = {4, 3, 1, 0}


def today_in_ist() -> date:
    """Return the current calendar date in India time (Asia/Kolkata)."""
    return datetime.now(IST).date()


def days_until_ist(target_date_str: str, today_ist: date) -> int:

    target = date.fromisoformat(target_date_str)

    return (target - today_ist).days


def send_telegram_message(bot_token: str, chat_id: str, text: str) -> bool:
    """Send a Telegram message via the Bot API. Returns True on HTTP 200."""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=15)
    return resp.status_code == 200


def find_chat_id_for_link_code(bot_token: str, code: str) -> str | None:
    """Check recent Telegram /start <code> messages and return matching chat_id."""
    url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
    resp = requests.get(url, timeout=15)
    if resp.status_code != 200:
        return None

    expected = f"/start {code}".strip()
    for update in reversed(resp.json().get("result", [])):
        msg = update.get("message") or {}
        text = (msg.get("text") or "").strip()
        if text == expected:
            chat_id = msg.get("chat", {}).get("id")
            if chat_id is not None:
                return str(chat_id)
    return None


def format_reminder_message(notice: dict[str, Any], label: str, target_date: str, days_left: int, reason: str) -> str:
    """Format a clear, actionable Telegram reminder message."""
    when = "TODAY" if days_left == 0 else f"in {days_left} day(s)"
    lines = [
        f"CampusPing Reminder ({when})",
        f"{notice['title']} [{notice.get('category', 'Notice')}]",
        f"{label}: {target_date}",
    ]
    if notice.get("action"):
        lines.append(f"Action: {notice['action']}")
    lines.append(f"Why: {reason}")
    return "\n".join(lines)


def compute_due_reminders(
    student: dict[str, Any],
    notices: list[dict[str, Any]],
    status_by_notice: dict[str, dict[str, Any]],
    today_ist: date,
) -> list[dict[str, Any]]:
    """Return a list of unsent reminders due today for a single student."""
    due: list[dict[str, Any]] = []
    for notice in notices:
        notice_id = notice["id"]
        status = status_by_notice.get(notice_id, {})
        if status.get("done"):
            continue

        matched, reason = matches_notice(student, notice)
        if not matched:
            continue

        already_sent = set(status.get("reminders_sent") or [])
        for entry in notice.get("dates") or []:
            target_date = entry.get("date", "")
            label = entry.get("label", "date")
            if not target_date:
                continue
            days_left = days_until_ist(target_date, today_ist)
            if days_left not in REMINDER_DAYS:
                continue
            reminder_key = f"{target_date}:{label}:{days_left}"
            if reminder_key in already_sent:
                continue

            due.append(
                {
                    "notice_id": notice_id,
                    "reminder_key": reminder_key,
                    "message": format_reminder_message(notice, label, target_date, days_left, reason),
                }
            )
    return due


def run_daily_reminders() -> int:
    """Fetch students/notices with service key and send due Telegram reminders."""
    load_dotenv()
    url = os.getenv("SUPABASE_URL", "").strip()
    secret_key = os.getenv("SUPABASE_SECRET_KEY", "").strip()
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

    if not url or not secret_key or not bot_token:
        raise ValueError("Missing SUPABASE_URL, SUPABASE_SECRET_KEY, or TELEGRAM_BOT_TOKEN.")

    client = create_client(url, secret_key)
    today_ist = today_in_ist()

    students = client.table("students").select("*").not_.is_("telegram_chat_id", "null").execute().data or []
    notices = client.table("notices").select("*").eq("status", "published").execute().data or []
    all_statuses = client.table("student_notice").select("*").execute().data or []

    sent_count = 0
    for student in students:
        sid = student["id"]
        chat_id = student.get("telegram_chat_id")
        if not chat_id:
            continue

        status_map = {
            row["notice_id"]: row for row in all_statuses if row["student_id"] == sid
        }
        due_items = compute_due_reminders(student, notices, status_map, today_ist)
        for item in due_items:
            if send_telegram_message(bot_token, chat_id, item["message"]):
                nid = item["notice_id"]
                existing = list((status_map.get(nid) or {}).get("reminders_sent") or [])
                existing.append(item["reminder_key"])
                client.table("student_notice").upsert(
                    {"student_id": sid, "notice_id": nid, "reminders_sent": existing}
                ).execute()
                sent_count += 1

    print(f"[{today_ist}] Sent {sent_count} reminder(s).")
    return sent_count


if __name__ == "__main__":
    run_daily_reminders()
