"""Presentation helpers for the CampusPing Streamlit app (HTML, CSS and display-only logic)."""

import random
from datetime import date
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

import streamlit as st

CSS_PATH = Path(__file__).parent / "assets" / "theme.css"
DUE_SOON_DAYS = 7


def _icon(body: str) -> str:
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48' fill='none' stroke='#f4d99a' "
        f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>"
    )
    return f"url(\"data:image/svg+xml,{quote(svg)}\")"


ICONS = {
    "book": _icon("<path d='M24 12C18 7 10 8 5 10v28c5-2 13-3 19 2 6-5 14-4 19-2V10c-5-2-13-3-19 2zv28'/>"),
    "cap": _icon("<path d='M3 18l21-9 21 9-21 9zM12 23v11c7 6 17 6 24 0V23M45 18v13'/>"),
    "pencil": _icon("<path d='M8 40l3-11L32 8l8 8-21 21zM27 13l8 8'/>"),
    "bulb": _icon("<path d='M18 34c0-6-7-8-7-17a13 13 0 0126 0c0 9-7 11-7 17zM19 40h10M21 44h6'/>"),
    "star": _icon("<path d='M24 5l5 13 14 1-11 9 4 14-12-8-12 8 4-14L5 19l14-1z'/>"),
    "atom": _icon(
        "<ellipse cx='24' cy='24' rx='20' ry='8'/><ellipse cx='24' cy='24' rx='20' ry='8' transform='rotate(60 24 24)'/>"
        "<ellipse cx='24' cy='24' rx='20' ry='8' transform='rotate(120 24 24)'/><circle cx='24' cy='24' r='2'/>"
    ),
}

# (icon, left %, top %, size px, seconds)
DOODLES = [
    ("book", 3, 16, 70, 9), ("cap", 90, 10, 82, 11), ("pencil", 6, 70, 60, 8),
    ("bulb", 93, 55, 56, 10), ("star", 14, 42, 30, 7), ("atom", 86, 82, 76, 13),
    ("star", 72, 5, 26, 6), ("book", 40, 90, 48, 12),
]


def inject_theme() -> None:
    """Load the stylesheet and draw the animated desk background."""
    st.html(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>")
    doodles = "".join(
        f'<span class="cp-doodle" style="left:{x}%;top:{y}%;--size:{size}px;--time:{secs}s;'
        f"--icon:{ICONS[name].replace(chr(34), chr(39))}\"></span>"
        for name, x, y, size, secs in DOODLES
    )
    motes = "".join(
        f'<span class="cp-mote" style="left:{(i * 37) % 100}%;--time:{11 + i % 7}s;animation-delay:-{i * 1.7:.1f}s"></span>'
        for i in range(14)
    )
    with st.container(key="backdrop"):
        st.html(f'<div class="cp-backdrop" aria-hidden="true"><div class="cp-lamp"></div>{doodles}{motes}</div>')


def masthead(subtitle: str) -> None:
    st.html(
        '<div class="cp-mast"><div class="cp-bell" aria-hidden="true"></div>'
        f"<div><h1>CampusPing</h1><p>{escape(subtitle)}</p></div></div>"
    )


def login_hero() -> None:
    steps = [
        ("Staff post it", "A circular is drafted by AI, then checked and published by a person.", "#f7e9a8", "-2deg", ".15s"),
        ("You see yours", "Only notices for your year, branch and division, with the reason.", "#cfe0c3", "1.5deg", ".3s"),
        ("Telegram pings", "Reminders 4, 3, 1 and 0 days before a date.", "#f1cfc2", "-1deg", ".45s"),
    ]
    cards = "".join(
        f'<div class="cp-step" style="--c:{color};--r:{tilt};--d:{delay}"><b>{title}</b><span>{text}</span></div>'
        for title, text, color, tilt, delay in steps
    )
    st.html(
        '<div class="cp-hero"><div class="cp-bell" aria-hidden="true"></div>'
        "<h1>The right notice, for the right student, on time.</h1>"
        "<p>CampusPing turns long college circulars into cards that say what to do, "
        "by when, and why you are seeing them.</p>"
        f'<div class="cp-steps">{cards}</div></div>'
    )


def heading(title: str, note: str = "") -> None:
    extra = f"<p>{escape(note)}</p>" if note else ""
    st.html(f'<div class="cp-heading">{escape(title)}</div>{extra}')


def id_card(email: str, role: str, profile: dict[str, Any] | None) -> str:
    if profile:
        name = profile.get("name") or "Student"
        detail = f"Year {profile.get('year')}, {profile.get('branch')}, Division {profile.get('division') or '-'}"
        tags = "".join(f'<span class="cp-tag">{escape(str(g))}</span>' for g in profile.get("groups") or [])
    else:
        name, detail, tags = "New here", "Profile not filled in yet", ""
    return (
        f'<div class="cp-id"><header>{escape(role)}</header><div><strong>{escape(name)}</strong>'
        f"<small>{escape(detail)}</small><small>{escape(email)}</small>{tags}</div></div>"
    )


def parse_date(value: Any) -> date | None:
    """Parse a YYYY-MM-DD string, returning None for anything unusable."""
    try:
        parsed = date.fromisoformat(str(value).strip())
    except ValueError:
        return None
    return parsed if 2000 <= parsed.year <= 2100 else None


def next_deadline(notice: dict[str, Any], today: date) -> tuple[date, str] | None:
    """Return the next upcoming (date, label), else the latest past one, else None."""
    dated = []
    for entry in notice.get("dates") or []:
        parsed = parse_date(entry.get("date"))
        if parsed:
            dated.append((parsed, str(entry.get("label") or "date")))
    if not dated:
        return None
    upcoming = [item for item in dated if item[0] >= today]
    return min(upcoming) if upcoming else max(dated)


def urgency(notice: dict[str, Any], today: date) -> str:
    """Classify a notice as today, urgent, soon, later, passed or undated."""
    found = next_deadline(notice, today)
    if not found:
        return "undated"
    days = (found[0] - today).days
    if days < 0:
        return "passed"
    if days == 0:
        return "today"
    if days <= 3:
        return "urgent"
    return "soon" if days <= DUE_SOON_DAYS else "later"


def sort_feed(feed: list[tuple[dict, str]], done_ids: set[str], today: date) -> list[tuple[dict, str]]:
    """Soonest upcoming date first, then undated, then passed, with done notices last."""

    def key(item: tuple[dict, str]) -> tuple[bool, int, int]:
        notice = item[0]
        found = next_deadline(notice, today)
        days = (found[0] - today).days if found else 0
        group = 1 if not found else (0 if days >= 0 else 2)
        return (notice["id"] in done_ids, group, abs(days))

    return sorted(feed, key=key)  # stable: ties stay newest-first


def summarise(feed: list[tuple[dict, str]], done_ids: set[str], today: date) -> dict[str, int]:
    open_notices = [n for n, _ in feed if n["id"] not in done_ids]
    return {
        "total": len(feed),
        "open": len(open_notices),
        "soon": sum(urgency(n, today) in ("today", "urgent", "soon") for n in open_notices),
        "done": len(feed) - len(open_notices),
    }


def progress_summary(stats: dict[str, int]) -> None:
    tiles = [
        (stats["open"], "still to do", "#cfe0c3", "-1.5deg", "0s"),
        (stats["soon"], "due within 7 days", "#f1cfc2", "1deg", ".1s"),
        (stats["done"], "done", "#f7e9a8", "-.6deg", ".2s"),
    ]
    html = "".join(
        f'<div class="cp-stat" style="--c:{c};--r:{r};--d:{d}"><b>{value}</b><span>{label}</span></div>'
        for value, label, c, r, d in tiles
    )
    percent = round(100 * stats["done"] / stats["total"]) if stats["total"] else 0
    st.html(
        f'<div class="cp-stats">{html}</div><div class="cp-progress">{stats["done"]} of {stats["total"]} '
        f'notices done<div class="cp-track"><div class="cp-fill" style="--w:{percent}%"></div></div></div>'
    )


def _countdown(days: int) -> str:
    if days == 0:
        return "Today"
    if days < 0:
        return "Passed"
    return "1 day left" if days == 1 else f"{days} days left"


def notice_card(notice: dict[str, Any], reason: str, is_done: bool, today: date) -> str:
    stamp = '<span class="cp-done-stamp">Done</span>' if is_done else ""
    parts = [
        f"<h3>{escape(str(notice.get('title', '')))}{stamp}</h3>",
        f'<span class="cp-cat">{escape(str(notice.get("category", "Other")))}</span>',
        f'<span class="cp-why">Why you received this: {escape(reason)}</span>',
    ]
    if notice.get("action"):
        parts.append(f'<div class="cp-action"><b>Action:</b> {escape(str(notice["action"]))}</div>')
    if notice.get("dates"):
        dates = "".join(
            f"<span><b>{escape(str(d.get('label', 'date')))}:</b> {escape(str(d.get('date', '')))}</span>"
            for d in notice["dates"]
        )
        parts.append(f'<div class="cp-dates">{dates}</div>')
    if notice.get("evidence"):
        parts.append(f'<div class="cp-evidence"><mark>"{escape(str(notice["evidence"]))}"</mark></div>')

    leaf = ""
    found = next_deadline(notice, today)
    if found:
        when, label = found
        status = "Done" if is_done else _countdown((when - today).days)
        leaf = (
            f'<div class="cp-leaf" title="{escape(label)}"><header>{when:%b %Y}</header>'
            f"<b>{when.day}</b><span>{status}</span></div>"
        )
    return f'<div class="cp-note"><div class="cp-note-main">{"".join(parts)}</div>{leaf}</div>'


def empty_state(title: str, text: str) -> None:
    st.html(f'<div class="cp-empty cp-pinned"><b>{escape(title)}</b>{escape(text)}</div>')


def confetti() -> None:
    colors = ["#d1ab62", "#f4d66c", "#93a882", "#c4643f", "#f8f1de"]
    pieces = "".join(
        f'<i style="left:{random.uniform(0, 100):.1f}%;background:{random.choice(colors)};'
        f"--x:{random.randint(-120, 120)}px;--d:{random.uniform(0, .5):.2f}s;"
        f'--time:{random.uniform(1.6, 2.8):.2f}s"></i>'
        for _ in range(70)
    )
    st.html(f'<div class="cp-confetti" aria-hidden="true">{pieces}</div>')
