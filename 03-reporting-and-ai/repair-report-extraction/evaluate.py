"""Evaluate a local repair-report baseline or captured document-model predictions."""

import argparse
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


LABELS = {
    "incident id": "incident_id",
    "asset id": "asset_id",
    "completed at": "completed_at_utc",
    "work summary": "work_summary",
}
FIELDS = tuple(LABELS.values())
FIELDS_SET = frozenset(FIELDS)
MIN_CONFIDENCE = 0.8
FIXTURES = Path(__file__).with_name("fixtures.json")


@dataclass(frozen=True)
class Prediction:
    value: str | None
    confidence: float | None = None


def utc(value):
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() is None:
        raise ValueError("An explicit timezone is required.")
    return parsed.astimezone(timezone.utc)


def normalize(field, prediction):
    value = prediction.strip() if isinstance(prediction, str) else ""
    if value and field == "completed_at_utc":
        try:
            return utc(value).isoformat()
        except ValueError:
            return value
    return value or None


def extract_baseline(text):
    """Parse explicit labels and abstain when a field has conflicting values."""
    candidates = {field: set() for field in FIELDS}
    for line in text.splitlines():
        label, _, value = line.partition(":")
        field = LABELS.get(label.strip().casefold())
        if field is not None:
            value = normalize(field, value)
            if value is not None:
                candidates[field].add(value)
    predictions = {
        field: Prediction(next(iter(values)) if len(values) == 1 else None)
        for field, values in candidates.items()
    }
    conflicts = [field for field, values in candidates.items() if len(values) > 1]
    return predictions, conflicts


def assess(predictions, context, *, require_confidence, conflicts=()):
    issues = []
    if context["repair_revision"] != context["current_repair_revision"]:
        issues.append("repair_revision:stale")
    if context["incident_status"] != "Supervisor review":
        issues.append("incident_status:not_in_review")
    for field in FIELDS:
        prediction = predictions.get(field, Prediction(None))
        value = normalize(field, prediction.value)
        if field in conflicts:
            issues.append(f"{field}:conflicting_candidates")
            continue
        if value is None:
            issues.append(f"{field}:missing")
            continue
        if require_confidence:
            confidence = prediction.confidence
            if (type(confidence) not in (int, float) or not 0 <= confidence <= 1
                    or not math.isfinite(confidence)):
                issues.append(f"{field}:invalid_or_missing_confidence")
            elif confidence < MIN_CONFIDENCE:
                issues.append(f"{field}:low_confidence")
        if field in ("incident_id", "asset_id") and value != context[field]:
            issues.append(f"{field}:record_mismatch")
        if field == "completed_at_utc":
            try:
                completed = utc(value)
            except ValueError:
                issues.append(f"{field}:invalid_timestamp")
            else:
                if not utc(context["acknowledged_at_utc"]) <= completed <= utc(context["received_at_utc"]):
                    issues.append(f"{field}:outside_incident_window")
    return ("manual_correction" if issues else "ready_for_supervisor"), issues


def evaluate(cases, provider_predictions=None):
    case_ids = {case["id"] for case in cases}
    if len(case_ids) != len(cases):
        raise ValueError("Fixture IDs must be unique.")
    if provider_predictions is not None and provider_predictions.keys() != case_ids:
        raise ValueError("Prediction IDs must match the fixture IDs exactly.")
    counts = {field: dict(labeled=0, emitted=0, correct=0) for field in FIELDS}
    results = []
    for case in cases:
        if provider_predictions is None:
            predictions, conflicts = extract_baseline(case["document"])
        else:
            fields = provider_predictions[case["id"]]
            if not isinstance(fields, dict) or fields.keys() - FIELDS_SET:
                raise ValueError(f"Unexpected prediction fields for {case['id']}.")
            predictions = {field: Prediction(**entry) for field, entry in fields.items()}
            conflicts = []
        route, issues = assess(predictions, case["context"],
                               require_confidence=provider_predictions is not None,
                               conflicts=conflicts)
        wrong_fields = []
        for field in FIELDS:
            actual = normalize(field, predictions.get(field, Prediction(None)).value)
            expected = normalize(field, case["labels"][field])
            counts[field]["labeled"] += expected is not None
            counts[field]["emitted"] += actual is not None
            counts[field]["correct"] += actual is not None and actual == expected
            if actual != expected:
                wrong_fields.append(field)
        results.append({
            "case": case["id"], "route": route, "expected_route": case["expected_route"],
            "issues": issues, "incorrect_or_missing_fields": wrong_fields,
        })
    for field in counts.values():
        field["precision"] = field["correct"] / field["emitted"] if field["emitted"] else None
        field["recall"] = field["correct"] / field["labeled"] if field["labeled"] else None
    return {
        "mode": "captured_provider_predictions" if provider_predictions is not None else "offline_label_baseline",
        "matched_routes": sum(result["route"] == result["expected_route"] for result in results),
        "unsafe_ready": sum(result["route"] == "ready_for_supervisor"
                            and (result["expected_route"] == "manual_correction"
                                 or bool(result["incorrect_or_missing_fields"])) for result in results),
        "exact_documents": sum(not result["incorrect_or_missing_fields"] for result in results),
        "fields": counts,
        "cases": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, help="Provider output mapped by fixture and field ID.")
    args = parser.parse_args()
    try:
        cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
        predictions = json.loads(args.predictions.read_text(encoding="utf-8")) if args.predictions else None
        if args.predictions and not isinstance(predictions, dict):
            raise ValueError("Provider predictions must be a JSON object.")
        result = evaluate(cases, predictions)
    except (OSError, ValueError, AttributeError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 1 if result["unsafe_ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
