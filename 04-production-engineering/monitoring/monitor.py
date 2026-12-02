"""Read a Metro operational snapshot and print findings without sending alerts."""

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "02-incident-workflow"))
from escalation_plan import plan_escalation, utc


ALERT_BUDGET = timedelta(minutes=10)
FLOW_FRESHNESS = timedelta(minutes=15)
REPORT_FRESHNESS = timedelta(hours=2)
RUN_OUTCOMES = {"Succeeded", "Failed", "Running", "No runs"}
REQUIRED_FLOWS = {"overdue-scan", "repair-review-watchdog"}
REQUIRED_REPORTS = {"contractor-performance"}


@dataclass(frozen=True, order=True)
class Finding:
    code: str
    reference: str


def index(rows, name):
    indexed = {}
    for row in rows:
        key = row[name]
        if not isinstance(key, str) or not key.strip() or key in indexed:
            raise ValueError(f"Missing or duplicate {name}.")
        indexed[key] = row
    return indexed


def observed(value, at):
    if value is None:
        return None
    timestamp = utc(value)
    if timestamp > at:
        raise ValueError("Observed timestamps cannot be later than the snapshot.")
    return timestamp


def delivery_findings(incidents, escalations, at):
    ledger = index(escalations, "EventKey")
    findings = []
    for identifier, incident in index(incidents, "IncidentId").items():
        expected = plan_escalation(incident, set(), at.isoformat())
        if expected["decision"] != "reserve escalation":
            continue
        key = expected["fields"]["EventKey"]
        entry = ledger.pop(key, None)
        due = utc(incident["AcknowledgementDueAtUtc"])
        late = at - due > ALERT_BUDGET
        if entry is None:
            if late:
                findings.append(Finding("ESCALATION_MISSING", key))
            continue
        if entry["IncidentId"] != identifier:
            raise ValueError(f"Mismatched incident reference for {key}.")
        detected = observed(entry["DetectedAtUtc"], at)
        if detected is None or detected <= due:
            raise ValueError(f"Invalid detection time for {key}.")
        status = entry["DeliveryStatus"]
        confirmation = observed(entry.get("DeliveryConfirmedAtUtc"), at)
        if status == "Sent":
            if confirmation is None or confirmation < detected:
                raise ValueError(f"Missing or invalid confirmation for {key}.")
            if confirmation - due > ALERT_BUDGET:
                findings.append(Finding("ALERT_SENT_LATE", key))
        elif status == "Pending" and late:
            findings.append(Finding("ALERT_PENDING_TOO_LONG", key))
        elif status in {"Failed", "Unknown"}:
            findings.append(Finding(f"ALERT_DELIVERY_{status.upper()}", key))
        elif status != "Pending":
            raise ValueError(f"Unexpected delivery status for {key}.")
        if status != "Sent" and confirmation is not None:
            raise ValueError(f"Unexpected confirmed time for {key}.")
    findings.extend(Finding("ESCALATION_UNMATCHED", key) for key in ledger)
    return findings


def run_findings(name, run, at, freshness, category):
    status = run["last_attempt_status"]
    if status not in RUN_OUTCOMES:
        raise ValueError(f"Unexpected run state for {name}.")
    succeeded = observed(run["last_success_utc"], at)
    findings = []
    if status == "Failed":
        findings.append(Finding(f"{category}_FAILED", name))
    if succeeded is None or at - succeeded > freshness:
        findings.append(Finding(f"{category}_SUCCESS_STALE", name))
    return findings


def inspect(data):
    at = utc(data["snapshot_utc"])
    findings = delivery_findings(data["incidents"], data["escalations"], at)
    flows = index(data["flows"], "name")
    reports = index(data["reports"], "name")
    findings.extend(Finding("FLOW_TELEMETRY_MISSING", name) for name in REQUIRED_FLOWS - flows.keys())
    findings.extend(Finding("REPORT_TELEMETRY_MISSING", name) for name in REQUIRED_REPORTS - reports.keys())
    for name, flow in flows.items():
        findings.extend(run_findings(name, flow, at, FLOW_FRESHNESS, "FLOW"))
    for name, report in reports.items():
        findings.extend(run_findings(name, report, at, REPORT_FRESHNESS, "REPORT_REFRESH"))
        watermark = observed(report["data_watermark_utc"], at)
        if watermark is None or at - watermark > REPORT_FRESHNESS:
            findings.append(Finding("REPORT_DATA_STALE", name))
    return sorted(findings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.snapshot.read_text(encoding="utf-8"))
        findings = inspect(data)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps({
        "snapshot_utc": data["snapshot_utc"],
        "result": "attention_required" if findings else "clear",
        "findings": [asdict(finding) for finding in findings],
    }, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
