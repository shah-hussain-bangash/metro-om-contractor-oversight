"""Evaluate a Metro pilot evidence record without authorizing deployment."""

import argparse
import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
GATES = {"release_verification", "access_review", "training_and_support", "service_measures", "rollback_rehearsal"}
INVENTORIES = {"incidents", "repair_revisions", "attachments", "escalations"}


def has_reference(value):
    return isinstance(value, str) and bool(value.strip())


def evaluate_uat(rows, expected):
    seen = set()
    issues = []
    for row in rows:
        case = row["case_id"]
        if case not in expected or case in seen:
            issues.append(f"Unexpected or duplicate UAT case: {case}")
        seen.add(case)
        if row["result"] != "pass" or not has_reference(row.get("evidence_ref")):
            issues.append(f"UAT case lacks a documented pass: {case}")
    issues.extend(f"UAT case missing: {case}" for case in sorted(expected - seen))
    return issues


def compare_inventory(source, target):
    issues = []
    if set(source) != INVENTORIES or set(target) != INVENTORIES:
        return ["Both migration inventories must cover incidents, repair revisions, attachments and escalations."]
    for name in sorted(INVENTORIES):
        left, right = source[name], target[name]
        for key in sorted(left.keys() | right.keys()):
            if not has_reference(key) or any(
                not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                for digest in (entry[key] for entry in (left, right) if key in entry)
            ):
                issues.append(f"Invalid migration fingerprint: {name}/{key}")
            elif key not in left or key not in right:
                issues.append(f"Migration key differs: {name}/{key}")
            elif left[key] != right[key]:
                issues.append(f"Migration content differs: {name}/{key}")
    return issues


def evaluate(record, expected):
    mode = record["mode"]
    if mode not in {"synthetic", "tenant"}:
        raise ValueError("Mode must be synthetic or tenant.")
    scope = record["scope"]
    issues = []
    for field in ("station_id", "asset_id", "contractor_id", "release_id", "evidence_run_id"):
        if not has_reference(scope.get(field)):
            issues.append(f"Pilot scope is missing {field}.")
    issues.extend(evaluate_uat(record["uat"], expected))
    gates = record["gates"]
    if set(gates) != GATES:
        issues.append("Readiness evidence must cover every required gate.")
    for gate in sorted(GATES & gates.keys()):
        proof = gates[gate]
        if proof.get("result") != "pass" or not has_reference(proof.get("evidence_ref")):
            issues.append(f"Readiness gate lacks a documented pass: {gate}")
    migration = record["migration"]
    if not has_reference(migration.get("checkpoint_ref")):
        issues.append("Migration checkpoint evidence is missing.")
    if not migration["source"].get("incidents"):
        issues.append("The checkpoint must contain at least one scoped incident for this migration rehearsal.")
    issues.extend(compare_inventory(migration["source"], migration["target"]))
    return {
        "mode": mode,
        "result": "no_go" if issues else ("rehearsal_passed" if mode == "synthetic" else "ready_for_owner_review"),
        "uat_cases_required": len(expected),
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        with (ROOT / "uat-cases.csv").open(encoding="utf-8", newline="") as source:
            expected = {row["case_id"] for row in csv.DictReader(source)}
        record = json.loads(args.record.read_text(encoding="utf-8"))
        result = evaluate(record, expected)
    except (OSError, ValueError, AttributeError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
