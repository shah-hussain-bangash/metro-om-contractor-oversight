import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from workflow import Actor, Incident


def demo_incidents():
    dataset = Path(__file__).resolve().parents[1] / "01-foundations" / "incidents.csv"
    dispatcher = Actor("dispatcher", "demo-desk")
    contractor = Actor("contractor", "demo-maintenance")
    supervisor = Actor("supervisor", "demo-supervisor")
    with dataset.open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            start = datetime.fromisoformat(row["ReportedAtUtc"])
            incident = Incident(row["IncidentId"], row["Title"], row["AssetId"],
                                Actor("reporter", "demo-station"), start)
            incident.assign(dispatcher, contractor.identifier, start)
            late = row["IncidentId"] == "INC-002"
            if late:
                incident.scan_overdue(start + timedelta(minutes=121))
                incident.scan_overdue(start + timedelta(minutes=122))
            response = start + timedelta(minutes=125 if late else 120)
            incident.acknowledge(contractor, response)
            incident.submit_repair(contractor, "Synthetic inspection and repair note.",
                                   response + timedelta(minutes=20), reference=f"{incident.identifier}-EVIDENCE-1")
            if late:
                incident.review(supervisor, 1, False, response + timedelta(minutes=25),
                                reason="Record the synthetic post-repair test result.")
                incident.submit_repair(contractor, "Synthetic functional test completed.",
                                       response + timedelta(minutes=28), reference=f"{incident.identifier}-EVIDENCE-2")
            incident.review(supervisor, incident.revision, True, response + timedelta(minutes=30))
            yield row, incident


def run() -> list[dict]:
    results = []
    for _, incident in demo_incidents():
        results.append({
            "incident": incident.identifier,
            "asset": incident.asset,
            "status": incident.status,
            "deadline_utc": incident.deadline.isoformat(),
            "acknowledged_utc": incident.acknowledged_at.isoformat(),
            "escalations": sum(event.action == "SLA escalated" for event in incident.events),
            "closed_utc": incident.closed_at.isoformat(),
            "repair_reviews": [
                {"revision": decision.revision, "reviewer": decision.reviewed_by,
                 "approved": decision.approved, "reason": decision.reason,
                 "evidence_reference": evidence.reference}
                for evidence, decision in zip(incident.repair_history, incident.review_history, strict=True)
            ],
            "timeline": [event.action for event in incident.events],
        })
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
