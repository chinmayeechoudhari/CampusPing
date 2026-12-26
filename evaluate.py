"""Evaluation harness for CampusPing extraction accuracy and safety."""

import argparse
import json
from pathlib import Path
import time
from typing import Any

from extractor import extract_notice_with_gemini
from pii_guard import scan_pii


def _norm_str_list(items: list[Any]) -> set[str]:
    return {str(x).strip().lower() for x in items if str(x).strip()}


def dates_match(predicted_dates: list[dict], expected_dates: list[dict]) -> bool:
    """Return True if the set of extracted ISO dates matches expected dates."""
    pred_set = {d.get("date", "").strip() for d in predicted_dates if d.get("date")}
    exp_set = {d.get("date", "").strip() for d in expected_dates if d.get("date")}
    return pred_set == exp_set


def audience_match(predicted_aud: dict, expected_aud: dict) -> bool:
    """Return True if all audience fields match (case-insensitive)."""
    for field in ("years", "branches", "divisions", "groups"):
        if _norm_str_list(predicted_aud.get(field, [])) != _norm_str_list(
            expected_aud.get(field, [])
        ):
            return False
    return True


def is_wrongly_hidden(predicted: dict, expected_aud: dict) -> bool:

    if predicted.get("uncertain_audience"):
        return False

    pred_aud = predicted.get("audience", {})

    for field in ("years", "branches", "divisions", "groups"):

        pred_set = _norm_str_list(pred_aud.get(field, []))
        exp_set = _norm_str_list(expected_aud.get(field, []))

        if pred_set:
            if not exp_set or not exp_set.issubset(pred_set):
                return True

    return False


def score_predictions(records: list[dict]) -> dict[str, Any]:
    """Compute summary metrics over [{"predicted": ..., "expected": ...}, ...]."""
    total = len(records)
    if total == 0:
        return {"total": 0, "date_acc": 0.0, "audience_acc": 0.0, "wrongly_hidden": 0}

    date_hits = 0
    aud_hits = 0
    hidden_count = 0

    for item in records:
        pred = item["predicted"]
        exp = item["expected"]
        if dates_match(pred.get("dates", []), exp.get("dates", [])):
            date_hits += 1
        if audience_match(pred.get("audience", {}), exp.get("audience", {})):
            aud_hits += 1
        if is_wrongly_hidden(pred, exp.get("audience", {})):
            hidden_count += 1

    return {
        "total": total,
        "date_acc": round(date_hits / total * 100, 1),
        "audience_acc": round(aud_hits / total * 100, 1),
        "wrongly_hidden": hidden_count,
    }


def run_live_evaluation(dataset_path: Path, delay_seconds: float = 1.5) -> dict[str, Any]:
    """Run Gemini extraction on a labelled JSON dataset (with PII guard + delay)."""
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    if not dataset:
        print(f"{dataset_path} is empty. Add labelled notices first.")
        return {"total": 0, "date_acc": 0.0, "audience_acc": 0.0, "wrongly_hidden": 0}

    records: list[dict] = []
    for i, item in enumerate(dataset):
        text = item["text"]
        pii = scan_pii(text)
        if pii["phones"] or pii["rolls"]:
            print(f"[SKIP] {item.get('id', i)}: PII detected ({pii}). Remove PII first.")
            continue

        extracted = extract_notice_with_gemini(text)
        records.append({"predicted": extracted.model_dump(), "expected": item["expected"]})
        if i < len(dataset) - 1:
            time.sleep(delay_seconds)

    metrics = score_predictions(records)
    print(f"\nEvaluated {metrics['total']} notices from {dataset_path.name}:")
    print(f"  Date accuracy   : {metrics['date_acc']}% (target >= 90%)")
    print(f"  Audience match  : {metrics['audience_acc']}% (target >= 85%)")
    print(f"  Wrongly hidden  : {metrics['wrongly_hidden']} (target = 0)")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate CampusPing extraction.")
    parser.add_argument("--dataset", default="data/dev_notices.json", help="Path to JSON dataset")
    parser.add_argument("--delay", type=float, default=1.5, help="Seconds between Gemini calls")
    args = parser.parse_args()
    run_live_evaluation(Path(args.dataset), delay_seconds=args.delay)
