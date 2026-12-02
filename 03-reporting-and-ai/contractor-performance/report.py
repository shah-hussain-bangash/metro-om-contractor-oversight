"""Build an incident-level snapshot and contractor KPIs using synthetic workflow data."""

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "02-incident-workflow"))
from run_demo import demo_incidents
from workflow import Actor, Incident


DEMO_CUTOFF = datetime(2027, 1, 12, 9, tzinfo=timezone.utc)


@dataclass(frozen=True)
class ReportRow:
    incident_id: str
    contractor_id: str
    station: str
    asset_id: str
    reported_utc: datetime
    snapshot_utc: datetime
    assigned_utc: datetime | None
    acknowledgement_due_utc: datetime | None
    acknowledged_utc: datetime | None
    closed_utc: datetime | None
    sla_outcome: str
    response_minutes: float | None
    approved_review_minutes: float | None


def demo_cases():
    for source, incident in demo_incidents():
        yield source["Station"], incident

    start = DEMO_CUTOFF.replace(hour=5)
    reporter = Actor("reporter", "demo-station-b")
    dispatcher = Actor("dispatcher", "demo-desk")
    contractor = Actor("contractor", "demo-mobility")
    for identifier, hours_after_start in (("INC-003", 0), ("INC-004", 3)):
        incident = Incident(identifier, "Synthetic door fault", "DOOR-01", reporter, start)
        incident.assign(dispatcher, contractor.identifier, start + timedelta(hours=hours_after_start))
        yield "Station B", incident
    yield "Station B", Incident("INC-005", "Synthetic lift fault", "LIFT-01", reporter, start)


def elapsed_minutes(start, end):
    return (end - start).total_seconds() / 60


def snapshot_row(station, incident, as_of):
    assigned = next((event.at for event in incident.events
                     if event.action == "assigned" and event.at <= as_of), None)
    due = incident.deadline if assigned is not None else None
    acknowledged = incident.acknowledged_at
    if acknowledged is not None and acknowledged > as_of:
        acknowledged = None
    closed = incident.closed_at
    if closed is not None and closed > as_of:
        closed = None

    if due is None:
        outcome = "Unassigned"
    elif acknowledged is not None:
        outcome = "On time" if acknowledged <= due else "Late"
    else:
        outcome = "Overdue open" if as_of > due else "Pending"

    review_minutes = None
    if closed is not None:
        approved = incident.review_history[-1]
        approved_evidence = incident.repair_history[approved.revision - 1]
        review_minutes = elapsed_minutes(approved_evidence.submitted_at, approved.reviewed_at)

    return ReportRow(
        incident.identifier, incident.contractor if assigned is not None else "Unassigned",
        station, incident.asset, incident.reported_at, as_of, assigned, due, acknowledged, closed,
        outcome, elapsed_minutes(assigned, acknowledged) if acknowledged is not None else None,
        review_minutes,
    )


def build_snapshot(cases, as_of):
    if as_of.utcoffset() != timedelta(0):
        raise ValueError("The reporting cutoff must be a UTC timestamp with an offset.")
    rows = [snapshot_row(station, incident, as_of) for station, incident in cases
            if incident.reported_at <= as_of]
    if len({row.incident_id for row in rows}) != len(rows):
        raise ValueError("Incident IDs must be unique within a snapshot.")
    return sorted(rows, key=lambda row: row.incident_id)


def median_or_none(values):
    present = [value for value in values if value is not None]
    return median(present) if present else None


def summarize(rows):
    on_time = sum(row.sla_outcome == "On time" for row in rows)
    late = sum(row.sla_outcome == "Late" for row in rows)
    overdue_open = sum(row.sla_outcome == "Overdue open" for row in rows)
    eligible = on_time + late + overdue_open
    return {
        "incidents": len(rows),
        "open_incidents": sum(row.closed_utc is None for row in rows),
        "overdue_open": overdue_open,
        "acknowledgement_breaches": late + overdue_open,
        "on_time_acknowledgements": on_time,
        "sla_eligible": eligible,
        "on_time_rate": on_time / eligible if eligible else None,
        "median_response_minutes": median_or_none(row.response_minutes for row in rows),
        "median_approved_review_minutes": median_or_none(row.approved_review_minutes for row in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=datetime.fromisoformat, default=DEMO_CUTOFF)
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    args = parser.parse_args()
    try:
        rows = build_snapshot(demo_cases(), args.as_of)
    except ValueError as error:
        parser.error(str(error))
    if args.format == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=ReportRow.__dataclass_fields__, lineterminator="\n")
        writer.writeheader()
        writer.writerows(asdict(row) for row in rows)
    else:
        contractors = defaultdict(list)
        for row in rows:
            contractors[row.contractor_id].append(row)
        print(json.dumps({
            "snapshot_utc": args.as_of.isoformat(),
            "total": summarize(rows),
            "by_contractor": {key: summarize(group) for key, group in sorted(contractors.items())},
        }, indent=2))


if __name__ == "__main__":
    main()
