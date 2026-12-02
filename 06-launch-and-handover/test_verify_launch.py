import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

from verify_launch import evaluate


ROOT = Path(__file__).resolve().parent


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "demo-launch-record.json").read_text(encoding="utf-8"))
        with (ROOT / "cutover-controls.csv").open(encoding="utf-8", newline="") as source:
            self.stages = {row["control_id"]: row["stage"] for row in csv.DictReader(source)}

    def test_synthetic_handover_passes_and_tenant_requires_owner_review(self):
        self.assertEqual(evaluate(self.record, self.stages),
                         {"mode": "synthetic", "result": "synthetic_handover_rehearsed", "blocking": [], "pending": []})
        self.record["mode"] = "tenant"
        self.assertEqual(evaluate(self.record, self.stages)["result"], "ready_for_support_owner_review")

    def test_precutover_holds_on_wrong_release_approval_or_missing_rollback(self):
        self.record["evaluated_at_utc"] = "2027-01-13T08:55:00Z"
        self.record["cutover_started_utc"] = None
        self.record["controls"] = {name: proof for name, proof in self.record["controls"].items()
                                   if self.stages[name] == "precutover"}
        self.assertEqual(evaluate(self.record, self.stages)["result"], "synthetic_ready_for_cutover")
        self.record["approvals"]["release_owner"]["candidate_sha256"] = "0" * 64
        self.record["controls"].pop("rollback_ready")
        result = evaluate(self.record, self.stages)
        self.assertEqual(result["result"], "hold_cutover")
        self.assertEqual(set(result["blocking"]), {
            "Approval is missing or does not match this cutover: release_owner",
            "Required evidence missing: rollback_ready",
        })

    def test_failed_smoke_after_cutover_requires_rollback_review(self):
        self.record["controls"]["alert_smoke"]["result"] = "fail"
        result = evaluate(self.record, self.stages)
        self.assertEqual(result["result"], "rollback_review_required")
        self.assertEqual(result["blocking"], ["Control lacks a timely documented pass: alert_smoke"])

    def test_missing_smoke_is_pending_then_blocks_at_deadline(self):
        for name in ("report_smoke", "review_scheduled", "handover_accepted"):
            self.record["controls"].pop(name)
        self.record["evaluated_at_utc"] = "2027-01-13T09:59:00Z"
        self.assertEqual(evaluate(self.record, self.stages)["result"], "verification_or_handover_pending")
        self.record["evaluated_at_utc"] = "2027-01-13T10:00:00Z"
        result = evaluate(self.record, self.stages)
        self.assertEqual(result["result"], "rollback_review_required")
        self.assertEqual(result["blocking"], ["Required evidence missing: report_smoke"])

    def test_support_acceptance_missing_holds_handover(self):
        self.record["controls"].pop("handover_accepted")
        result = evaluate(self.record, self.stages)
        self.assertEqual(result["result"], "verification_or_handover_pending")
        self.assertEqual(result["pending"], ["Awaiting evidence: handover_accepted"])

    def test_handover_acceptance_cannot_precede_smoke_verification(self):
        self.record["controls"]["handover_accepted"]["at_utc"] = "2027-01-13T09:30:00Z"
        result = evaluate(self.record, self.stages)
        self.assertEqual(result["result"], "verification_or_handover_pending")
        self.assertEqual(result["pending"], ["Control lacks a timely documented pass: handover_accepted"])

    def test_cli_reports_synthetic_status(self):
        run = subprocess.run([sys.executable, str(ROOT / "verify_launch.py"), str(ROOT / "demo-launch-record.json")],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["result"], "synthetic_handover_rehearsed")


if __name__ == "__main__":
    unittest.main()
