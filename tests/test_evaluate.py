"""Offline unit tests for CampusPing evaluation metrics."""

from evaluate import audience_match, dates_match, is_wrongly_hidden, score_predictions


def test_dates_and_audience_match():
    pred_dates = [{"label": "last date", "date": "2027-02-05"}]
    exp_dates = [{"label": "deadline", "date": "2027-02-05"}]
    assert dates_match(pred_dates, exp_dates) is True

    pred_aud = {"years": [3], "branches": ["ai&ds"], "divisions": ["a"], "groups": []}
    exp_aud = {"years": [3], "branches": ["AI&DS"], "divisions": ["A"], "groups": []}
    assert audience_match(pred_aud, exp_aud) is True


def test_is_wrongly_hidden_when_too_narrow():
    pred = {
        "uncertain_audience": False,
        "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
    }
    exp_aud = {"years": [3], "branches": ["AI&DS", "CSE"], "divisions": [], "groups": []}
    assert is_wrongly_hidden(pred, exp_aud) is True


def test_is_not_hidden_when_uncertain_or_broader():
    pred_uncertain = {
        "uncertain_audience": True,
        "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
    }
    exp_aud = {"years": [3], "branches": ["AI&DS", "CSE"], "divisions": [], "groups": []}
    assert is_wrongly_hidden(pred_uncertain, exp_aud) is False

    pred_broader = {
        "uncertain_audience": False,
        "audience": {"years": [3], "branches": [], "divisions": [], "groups": []},
    }
    assert is_wrongly_hidden(pred_broader, exp_aud) is False


def test_score_predictions_summary():
    records = [
        {
            "predicted": {
                "dates": [{"label": "deadline", "date": "2027-02-05"}],
                "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
                "uncertain_audience": False,
            },
            "expected": {
                "dates": [{"label": "deadline", "date": "2027-02-05"}],
                "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
            },
        },
        {
            "predicted": {
                "dates": [{"label": "deadline", "date": "2027-02-06"}],
                "audience": {"years": [3], "branches": ["AI&DS"], "divisions": [], "groups": []},
                "uncertain_audience": False,
            },
            "expected": {
                "dates": [{"label": "deadline", "date": "2027-02-05"}],
                "audience": {"years": [3], "branches": [], "divisions": [], "groups": []},
            },
        },
    ]
    metrics = score_predictions(records)
    assert metrics["total"] == 2
    assert metrics["date_acc"] == 50.0
    assert metrics["audience_acc"] == 50.0
    assert metrics["wrongly_hidden"] == 1
