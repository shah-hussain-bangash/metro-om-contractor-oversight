"""Run the local Metro validation suites and representative synthetic rehearsals."""

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "02-incident-workflow"
REPORT = "03-reporting-and-ai/contractor-performance"
EXTRACTION = "03-reporting-and-ai/repair-report-extraction"
RISK = "03-reporting-and-ai/sla-risk"
RELEASE = "04-production-engineering/release-readiness"
RECOVERY = "04-production-engineering/recovery-rehearsal"
MONITORING = "04-production-engineering/monitoring"
PILOT = "05-controlled-pilot"
LAUNCH = "06-launch-and-handover"


def run_json(*arguments, expected_exit=0):
    process = subprocess.run([sys.executable, *arguments], cwd=ROOT, capture_output=True, text=True, check=False)
    if process.returncode != expected_exit:
        raise RuntimeError(f"{arguments[0]} exited {process.returncode}: {process.stderr.strip()}")
    return json.loads(process.stdout)


def check(label, passed):
    if not passed:
        raise RuntimeError(f"Synthetic rehearsal failed: {label}")
    print(f"PASS {label}", flush=True)


def main():
    try:
        suites = [(WORKFLOW, "tests")] + [
            (ROOT, folder) for folder in (REPORT, EXTRACTION, RISK, RELEASE, RECOVERY, MONITORING, PILOT, LAUNCH)
        ]
        for workdir, suite in suites:
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", suite],
                           cwd=workdir, check=True)

        setup = run_json("02-incident-workflow/sharepoint/plan_requests.py")
        check("SharePoint request plan", len(setup["create_lists"]) == 3
              and len(setup["seed_incidents_after_schema_verification"]) == 2)
        timeline = run_json("02-incident-workflow/run_demo.py")
        check("Incident escalation and repair approval",
              [(case["status"], case["escalations"]) for case in timeline] == [("Closed", 0), ("Closed", 1)]
              and [review["approved"] for review in timeline[1]["repair_reviews"]] == [False, True])
        report = run_json(f"{REPORT}/report.py")["total"]
        check("Report reconciliation", report["incidents"] == 5 and report["acknowledgement_breaches"] == 2)
        extraction = run_json(f"{EXTRACTION}/evaluate.py")
        check("Extraction and supervisor routing", extraction["matched_routes"] == 8 and extraction["unsafe_ready"] == 0)
        risk = run_json(f"{RISK}/evaluate_risk.py")
        check("SLA risk holdout reconciliation", risk["test_cases_pending_at_checkpoint"] == 292
              and risk["three_signal_model"]["false_negatives"] + risk["three_signal_model"]["true_positives"]
              == risk["test_breaches"])
        release = run_json(f"{RELEASE}/verify_release.py", "--manifest", f"{RELEASE}/demo-release.json",
                           "--artifact", f"{RELEASE}/demo-artifact.txt", "--observations",
                           f"{RELEASE}/demo-observations.csv")
        check("Release rehearsal", release["result"] == "checks_passed")
        recovery = run_json(f"{RECOVERY}/rehearse.py")
        check("Restore and replay", recovery["result"] == "reconciled"
              and recovery["duplicate_rows_on_repeat_replay"] == 0)
        monitor = run_json(f"{MONITORING}/monitor.py", f"{MONITORING}/failure-drill.json", expected_exit=1)
        check("Monitoring failure drill", monitor["result"] == "attention_required" and len(monitor["findings"]) == 8)
        pilot = run_json(f"{PILOT}/check_pilot.py", f"{PILOT}/demo-pilot-evidence.json")
        check("Controlled pilot decision", pilot["result"] == "rehearsal_passed")
        launch = run_json(f"{LAUNCH}/verify_launch.py", f"{LAUNCH}/demo-launch-record.json")
        check("Launch and handover decision", launch["result"] == "synthetic_handover_rehearsed")
    except (RuntimeError, subprocess.CalledProcessError, ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 1

    print("Metro local preflight passed. Microsoft tenant validation is pending.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
