"""Check a Metro production promotion record offline. This command makes no changes."""

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STAGES = ("development", "test", "production")
BINDINGS = ("environment_id", "operational_store_id", "evidence_store_id",
            "report_workspace_id", "connection_binding_id")


def text_value(value):
    return isinstance(value, str) and bool(value.strip())


def verify_access(cases, observations):
    expected = {row["case_id"]: row["expected"] for row in cases}
    seen = set()
    issues = []
    for row in observations:
        case_id = row["case_id"]
        if case_id not in expected:
            issues.append(f"Access observation has an unknown case ID: {case_id}")
            continue
        if case_id in seen:
            issues.append(f"Duplicate access observation: {case_id}")
        seen.add(case_id)
        if row["observed"] != expected[case_id]:
            issues.append(f"Access outcome mismatch: {case_id}")
        if not text_value(row["evidence_ref"]):
            issues.append(f"Access evidence missing: {case_id}")
    issues.extend(f"Access observation missing: {case_id}" for case_id in sorted(expected.keys() - seen))
    return issues


def verify_environment(environments):
    if set(environments) != set(STAGES):
        return ["The inventory must contain development, test and production."]
    issues = []
    for binding in BINDINGS:
        values = [environments[stage].get(binding) for stage in STAGES]
        if not all(text_value(value) for value in values):
            issues.append(f"Environment binding missing: {binding}")
        elif len({value.strip().casefold() for value in values}) != len(STAGES):
            issues.append(f"Environment binding is shared: {binding}")
    for stage in STAGES:
        environment = environments[stage]
        expected_data = "restricted" if stage == "production" else "synthetic"
        expected_notifications = "operational" if stage == "production" else "sandbox"
        if environment.get("data_class") != expected_data:
            issues.append(f"Data classification mismatch: {stage}")
        if environment.get("notification_mode") != expected_notifications:
            issues.append(f"Notification mode mismatch: {stage}")
    return issues


def verify(manifest, artifact_digest, cases, observations, observations_digest):
    issues = verify_access(cases, observations)
    if manifest.get("target") != "production" or manifest.get("package_type") != "managed":
        issues.append("Production promotion requires a managed solution.")
    version = manifest.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", version):
        issues.append("The solution version must contain four numeric components.")
    environments = manifest.get("environments", {})
    issues.extend(verify_environment(environments))
    tested = manifest.get("tested", {})
    binding_review = manifest.get("target_binding_review", {})
    approval = manifest.get("release_approval", {})
    for record, label in ((tested, "Test run"), (binding_review, "Target binding review"), (approval, "Release approval")):
        if not text_value(record.get("evidence_ref")):
            issues.append(f"{label} evidence is missing.")
    if tested.get("environment_id") != environments.get("test", {}).get("environment_id"):
        issues.append("Test evidence names a different environment.")
    if binding_review.get("environment_id") != environments.get("production", {}).get("environment_id"):
        issues.append("Binding review names a different target environment.")
    if tested.get("artifact_sha256") != artifact_digest:
        issues.append("The package differs from the tested artifact.")
    if tested.get("access_observations_sha256") != observations_digest:
        issues.append("The access observations differ from the test evidence.")
    if approval.get("artifact_sha256") != artifact_digest:
        issues.append("The package differs from the approved artifact.")
    return issues


def read_rows(content, columns, filename):
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != columns:
        raise ValueError(f"Unexpected CSV columns in {filename}.")
    rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Incomplete CSV record in {filename}.")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--artifact", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        with args.artifact.open("rb") as artifact:
            digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        policy = ROOT / "access-cases.csv"
        cases = read_rows(policy.read_bytes(), ["case_id", "role", "surface", "operation", "scope", "expected"], policy.name)
        observations_bytes = args.observations.read_bytes()
        observations = read_rows(observations_bytes, ["case_id", "observed", "evidence_ref"], args.observations.name)
        issues = verify(manifest, digest, cases, observations, hashlib.sha256(observations_bytes).hexdigest())
    except (OSError, ValueError, AttributeError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps({"result": "blocked" if issues else "checks_passed",
                      "required_access_cases": len(cases), "issues": issues}, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
