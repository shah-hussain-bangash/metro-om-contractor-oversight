"""Evaluate recorded Metro cutover evidence without deploying or authorizing a release."""

import argparse
import csv
import json
import re
from datetime import datetime, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parent
APPROVERS = {"operations_sponsor", "release_owner"}


def utc(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() != timedelta(0):
        raise ValueError("Launch timestamps must use UTC.")
    return result


def provided(value):
    return isinstance(value, str) and bool(value.strip())


def plan_times(record):
    window = record["window"]
    start, end = utc(window["opens_utc"]), utc(window["closes_utc"])
    verification_due = utc(window["verification_due_utc"])
    as_of = utc(record["evaluated_at_utc"])
    actual = utc(record["cutover_started_utc"]) if record.get("cutover_started_utc") is not None else None
    if not start < end or verification_due < end:
        raise ValueError("The cutover window and verification deadline must be in order.")
    if actual is not None and actual > as_of:
        raise ValueError("Cutover start is later than the evaluation time.")
    return start, end, verification_due, as_of, actual


def evaluate(record, stages):
    mode = record["mode"]
    if mode not in {"synthetic", "tenant"}:
        raise ValueError("Mode must be synthetic or tenant.")
    start, end, verification_due, as_of, actual = plan_times(record)
    blocking = []
    pending = []
    candidate = record["candidate"]
    digest = candidate["sha256"]
    if not provided(candidate["release_id"]) or not provided(candidate["scope_ref"]):
        blocking.append("Candidate release or approved scope is missing.")
    if not provided(record["window"]["reference"]):
        blocking.append("Cutover window reference is missing.")
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        blocking.append("Candidate SHA-256 is invalid.")
    if actual is None and as_of >= end:
        blocking.append("The cutover window has expired.")
    if actual is not None and not start <= actual < end:
        blocking.append("Cutover started outside the recorded window.")

    approvals = record["approvals"]
    if set(approvals) != APPROVERS:
        blocking.append("Operations sponsor and release owner approval are required.")
    approval_cutoff = min(as_of, end if actual is None else actual)
    approval_times = []
    for role in sorted(APPROVERS & approvals.keys()):
        approval = approvals[role]
        signed_at = utc(approval["at_utc"])
        approval_times.append(signed_at)
        if (approval["decision"] != "approve" or approval["candidate_sha256"] != digest
                or approval["scope_ref"] != candidate["scope_ref"]
                or approval["window_ref"] != record["window"]["reference"]
                or not provided(approval["evidence_ref"]) or signed_at > approval_cutoff):
            blocking.append(f"Approval is missing or does not match this cutover: {role}")

    observed = record["controls"]
    blocking.extend(f"Unknown cutover control: {name}" for name in sorted(observed.keys() - stages.keys()))
    handover_start = None
    if actual is not None:
        postcutover_times = [utc(observed[name]["at_utc"]) for name, stage in stages.items()
                             if stage == "postcutover" and observed.get(name) is not None]
        handover_start = max([actual, *postcutover_times])
    for name, stage in stages.items():
        proof = observed.get(name)
        if stage != "precutover" and actual is None:
            if proof is not None:
                blocking.append(f"Unexpected evidence before cutover: {name}")
            continue
        if proof is not None:
            at = utc(proof["at_utc"])
            latest = min([as_of, *approval_times]) if stage == "precutover" else as_of
            earliest = {"precutover": None, "postcutover": actual, "handover": handover_start}[stage]
            valid = (provided(proof["evidence_ref"]) and at <= latest
                     and (earliest is None or earliest <= at)
                     and (stage != "postcutover" or at <= verification_due))
            if not valid or proof["result"] != "pass":
                destination = pending if stage == "handover" else blocking
                destination.append(f"Control lacks a timely documented pass: {name}")
        elif stage == "handover" or (stage == "postcutover" and as_of < verification_due):
            pending.append(f"Awaiting evidence: {name}")
        else:
            blocking.append(f"Required evidence missing: {name}")

    if blocking:
        result = "hold_cutover" if actual is None else "rollback_review_required"
    elif actual is None:
        result = "synthetic_ready_for_cutover" if mode == "synthetic" else "ready_for_release_owner_review"
    elif pending:
        result = "verification_or_handover_pending"
    else:
        result = "synthetic_handover_rehearsed" if mode == "synthetic" else "ready_for_support_owner_review"
    return {"mode": mode, "result": result, "blocking": blocking, "pending": pending}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        with (ROOT / "cutover-controls.csv").open(encoding="utf-8", newline="") as source:
            stages = {row["control_id"]: row["stage"] for row in csv.DictReader(source)}
        result = evaluate(json.loads(args.record.read_text(encoding="utf-8")), stages)
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 1 if result["blocking"] or result["pending"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
