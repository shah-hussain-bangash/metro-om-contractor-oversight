"""Time a synthetic Metro backup and an isolated restore using SQLite."""

import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "02-incident-workflow"))
from run_demo import demo_incidents


SNAPSHOT_TIME = datetime(2027, 1, 12, 9, tzinfo=timezone.utc)
INTERRUPTION_TIME = SNAPSHOT_TIME + timedelta(minutes=5)
POST_BACKUP_INCIDENT = ("INC-004", "Station B", "LIFT-02", "Reported", None, None, None, None)
TABLES = ("incidents", "repair_evidence", "attachments", "escalations")
SCHEMA = """
CREATE TABLE incidents (
    incident_id TEXT PRIMARY KEY, station TEXT NOT NULL, asset_id TEXT NOT NULL,
    status TEXT NOT NULL, contractor_id TEXT, due_utc TEXT, acknowledged_utc TEXT, closed_utc TEXT
);
CREATE TABLE repair_evidence (
    incident_id TEXT NOT NULL REFERENCES incidents, revision INTEGER NOT NULL, submitter TEXT NOT NULL,
    submitted_utc TEXT NOT NULL, reviewer TEXT NOT NULL, reviewed_utc TEXT NOT NULL,
    decision TEXT NOT NULL, review_reason TEXT NOT NULL,
    PRIMARY KEY (incident_id, revision)
);
CREATE TABLE attachments (
    evidence_ref TEXT PRIMARY KEY, incident_id TEXT NOT NULL, revision INTEGER NOT NULL,
    body BLOB NOT NULL,
    FOREIGN KEY (incident_id, revision) REFERENCES repair_evidence (incident_id, revision)
);
CREATE TABLE escalations (
    event_key TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents,
    detected_utc TEXT NOT NULL, delivery_state TEXT NOT NULL
);
"""


def iso(timestamp):
    return timestamp.isoformat() if timestamp is not None else None


def connect(path, *, readonly=False):
    location = path.resolve().as_uri() + "?mode=ro" if readonly else path
    connection = sqlite3.connect(location, uri=readonly)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def seed(connection):
    connection.executescript(SCHEMA)
    with connection:
        for source, incident in demo_incidents():
            connection.execute("INSERT INTO incidents VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                incident.identifier, source["Station"], incident.asset, incident.status, incident.contractor,
                iso(incident.deadline), iso(incident.acknowledged_at), iso(incident.closed_at),
            ))
            for evidence, decision in zip(incident.repair_history, incident.review_history, strict=True):
                connection.execute("INSERT INTO repair_evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                    incident.identifier, evidence.revision, evidence.submitted_by, iso(evidence.submitted_at),
                    decision.reviewed_by, iso(decision.reviewed_at),
                    "Approved" if decision.approved else "Returned", decision.reason,
                ))
                connection.execute("INSERT INTO attachments VALUES (?, ?, ?, ?)", (
                    evidence.reference, incident.identifier, evidence.revision, evidence.notes.encode("utf-8"),
                ))
            if incident.escalated_at:
                connection.execute("INSERT INTO escalations VALUES (?, ?, ?, ?)", (
                    f"{incident.identifier}:ack:1", incident.identifier, iso(incident.escalated_at), "Sent",
                ))
        connection.execute("INSERT INTO incidents VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            "INC-003", "Station B", "DOOR-01", "Assigned", "demo-mobility",
            iso(SNAPSHOT_TIME + timedelta(hours=1)), None, None,
        ))


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def snapshot(connection):
    if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity check failed.")
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("The snapshot contains orphaned records.")
    return {table: connection.execute(f"SELECT * FROM {table} ORDER BY 1, 2").fetchall() for table in TABLES}


def reconcile(expected, actual):
    differences = [table for table in TABLES if expected[table] != actual[table]]
    if differences:
        raise ValueError("Reconciliation differences in " + ", ".join(differences))


def restore(backup_path, target_path, expected_sha):
    if sha256(backup_path) != expected_sha:
        raise ValueError("Backup checksum does not match the recorded digest.")
    # Reserve a new target. The drill must never replace an existing store.
    with target_path.open("xb"):
        pass
    try:
        with closing(connect(backup_path, readonly=True)) as source, closing(connect(target_path)) as target:
            source.backup(target)
            return snapshot(target)
    except Exception:
        target_path.unlink(missing_ok=True)
        raise


def replay_incident(connection, row):
    with connection:
        cursor = connection.execute(
            "INSERT INTO incidents VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(incident_id) DO NOTHING",
            row,
        )
        saved = connection.execute("SELECT * FROM incidents WHERE incident_id = ?", (row[0],)).fetchone()
        if saved != row:
            raise ValueError(f"Recovery journal conflicts with an existing incident: {row[0]}")
        return cursor.rowcount


def measure(start):
    return round((perf_counter() - start) * 1000, 3)


def run(directory):
    backup_path = directory / "backup.sqlite"
    target_path = directory / "restored.sqlite"
    journal_path = directory / "post-backup-journal.json"
    with closing(connect(directory / "source.sqlite")) as source:
        seed(source)
        expected_backup = snapshot(source)
        started = perf_counter()
        with closing(connect(backup_path)) as backup:
            source.backup(backup)
        digest = sha256(backup_path)
        backup_ms = measure(started)

        # The separate journal represents one confirmed write after the recovery point.
        journal_path.write_text(json.dumps(POST_BACKUP_INCIDENT), encoding="utf-8")
        replay_incident(source, POST_BACKUP_INCIDENT)
        expected_after_replay = snapshot(source)

    started = perf_counter()
    restored = restore(backup_path, target_path, digest)
    reconcile(expected_backup, restored)
    with closing(connect(target_path)) as target:
        row = tuple(json.loads(journal_path.read_text(encoding="utf-8")))
        replayed = replay_incident(target, row)
        repeated = replay_incident(target, row)
        final = snapshot(target)
    reconcile(expected_after_replay, final)
    return {
        "result": "reconciled",
        "simulated_recovery_point_utc": SNAPSHOT_TIME.isoformat(),
        "simulated_interruption_utc": INTERRUPTION_TIME.isoformat(),
        "simulated_snapshot_age_minutes": (INTERRUPTION_TIME - SNAPSHOT_TIME).total_seconds() / 60,
        "local_backup_ms": backup_ms,
        "local_restore_replay_and_reconcile_ms": measure(started),
        "restored_counts": {table: len(rows) for table, rows in restored.items()},
        "final_counts": {table: len(rows) for table, rows in final.items()},
        "post_backup_incidents_replayed": replayed,
        "duplicate_rows_on_repeat_replay": repeated,
        "unreconciled_known_writes": 0,
    }


if __name__ == "__main__":
    with TemporaryDirectory(prefix="metro-recovery-") as directory:
        print(json.dumps(run(Path(directory)), indent=2))
