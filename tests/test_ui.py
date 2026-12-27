"""Unit tests for the display-only helpers in ui.py."""

from datetime import date

from ui import next_deadline, notice_card, parse_date, sort_feed, summarise, urgency

TODAY = date(2027, 2, 2)


def notice(nid, *dates):
    return {"id": nid, "title": nid, "dates": [{"label": "deadline", "date": d} for d in dates]}


def test_bad_dates_are_ignored():
    assert parse_date("5th Feb") is None
    assert parse_date(None) is None
    assert urgency(notice("a", "soon"), TODAY) == "undated"


def test_next_deadline_prefers_upcoming_date():
    assert next_deadline(notice("a", "2027-02-01", "2027-02-05"), TODAY)[0] == date(2027, 2, 5)


def test_urgency_levels():
    levels = {"2027-02-01": "passed", "2027-02-02": "today", "2027-02-05": "urgent",
              "2027-02-09": "soon", "2027-02-10": "later"}
    for day, expected in levels.items():
        assert urgency(notice("a", day), TODAY) == expected


def test_sort_and_summary():
    feed = [(n, "") for n in (
        notice("done", "2027-02-02"), notice("old", "2027-01-01"), notice("none"),
        notice("later", "2027-03-01"), notice("next", "2027-02-03"),
    )]
    ordered = [n["id"] for n, _ in sort_feed(feed, {"done"}, TODAY)]
    assert ordered == ["next", "later", "none", "old", "done"]
    assert summarise(feed, {"done"}, TODAY) == {"total": 5, "open": 4, "soon": 1, "done": 1}


def test_notice_card_escapes_html():
    html = notice_card({"title": "<script>x</script>", "evidence": "<img src=x>"}, "<b>", False, TODAY)
    assert "<script>" not in html and "<img" not in html and "<b>" not in html.split("Why you received this:")[1]
