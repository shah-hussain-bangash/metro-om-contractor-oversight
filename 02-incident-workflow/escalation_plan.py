"""Evaluate incident and escalation snapshots offline. Prints proposed actions only."""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

CONTRACT = json.loads(
    Path(__file__).with_name("power-automate").joinpath("flow-contract.json").read_text(encoding="utf-8")
)


def utc(value: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("A workflow timestamp is missing.")
    parsed = datetime.fromisoformat(value)
    if parsed.utcoffset() != timedelta(0):
        raise ValueError("Workflow timestamps must be UTC.")
    return parsed


def assignment_fields(contractor: str, assigned_at: str) -> dict:
    if not contractor.strip():
        raise ValueError("An assigned contractor is required.")
    assigned = utc(assigned_at)
    due = assigned + timedelta(hours=CONTRACT["demoSlaHours"])
    return {
        "Status": CONTRACT["assignment"]["after"],
        "ContractorId": contractor,
        "AssignedAtUtc": assigned.isoformat(),
        "AcknowledgementDueAtUtc": due.isoformat(),
    }


def plan_escalation(incident: dict, existing_keys: set[str], at: str) -> dict:
    identifier = incident["IncidentId"]
    if not isinstance(identifier, str) or not re.fullmatch(r"INC-[A-Z0-9-]{1,60}", identifier):
        raise ValueError("A valid incident reference is required.")
    status = incident["Status"]
    now = utc(at)
    if status == CONTRACT["assignment"]["before"]:
        return {"decision": "unassigned"}
    if status not in ("Assigned", "Acknowledged", "Supervisor review", "Closed"):
        raise ValueError("Unexpected incident status.")
    due = utc(incident.get("AcknowledgementDueAtUtc"))
    acknowledged = incident.get("AcknowledgedAtUtc")
    if status == "Assigned" and not acknowledged:
        actual = now
    else:
        actual = utc(acknowledged)
        if actual > now:
            raise ValueError("Acknowledgement cannot be in the future.")
    if actual <= due:
        return {"decision": "on time" if acknowledged else "wait"}
    key = identifier + CONTRACT["eventKeySuffix"]
    if key in existing_keys:
        return {"decision": "already recorded", "eventKey": key}
    return {
        "decision": "reserve escalation",
        "fields": {
            "Title": identifier + " acknowledgement overdue",
            "EventKey": key,
            "IncidentId": identifier,
            "DetectedAtUtc": now.isoformat(),
            "DeliveryStatus": CONTRACT["escalation"]["initialDeliveryStatus"],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--at", default=datetime.now(timezone.utc).isoformat(), help="Evaluation UTC timestamp")
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
        print(json.dumps(plan_escalation(snapshot["incident"], set(snapshot["existingEventKeys"]), args.at), indent=2))
    except (OSError, TypeError, KeyError, ValueError) as error:
        parser.error(str(error))
