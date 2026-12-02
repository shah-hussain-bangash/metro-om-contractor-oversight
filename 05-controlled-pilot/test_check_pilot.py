import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

from check_pilot import evaluate


ROOT = Path(__file__).resolve().parent


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads((ROOT / "demo-pilot-evidence.json").read_text(encoding="utf-8"))
        with (ROOT / "uat-cases.csv").open(encoding="utf-8", newline="") as source:
            self.expected = {row["case_id"] for row in csv.DictReader(source)}

    def test_clean_synthetic_run_has_no_go_live_authority(self):
        self.assertEqual(evaluate(self.record, self.expected),
                         {"mode": "synthetic", "result": "rehearsal_passed", "uat_cases_required": 12, "issues": []})
        self.record["mode"] = "tenant"
        self.assertEqual(evaluate(self.record, self.expected)["result"], "ready_for_owner_review")

    def test_failed_uat_missing_result_and_gate_block_pilot(self):
        self.record["uat"][6]["result"] = "fail"
        self.record["uat"].pop()
        self.record["uat"].append(self.record["uat"][0].copy())
        self.record["gates"]["rollback_rehearsal"]["evidence_ref"] = ""
        result = evaluate(self.record, self.expected)
        self.assertEqual(result["result"], "no_go")
        self.assertEqual(set(result["issues"]), {
            "UAT case lacks a documented pass: UAT-07", "UAT case missing: UAT-12",
            "Unexpected or duplicate UAT case: UAT-01", "Readiness gate lacks a documented pass: rollback_rehearsal",
        })

    def test_identical_row_counts_cannot_hide_changed_attachment_or_replaced_incident(self):
        target = self.record["migration"]["target"]
        target["attachments"]["INC-002-EVIDENCE-2"] = "0" * 64
        target["incidents"]["INC-003"] = target["incidents"].pop("INC-002")
        result = evaluate(self.record, self.expected)
        self.assertEqual(result["result"], "no_go")
        self.assertEqual(set(result["issues"]), {
            "Migration content differs: attachments/INC-002-EVIDENCE-2",
            "Migration key differs: incidents/INC-002",
            "Migration key differs: incidents/INC-003",
        })

    def test_empty_checkpoint_and_unscoped_release_are_blocked(self):
        self.record["migration"]["source"]["incidents"].clear()
        self.record["migration"]["target"]["incidents"].clear()
        self.record["scope"]["station_id"] = ""
        self.assertEqual(evaluate(self.record, self.expected)["result"], "no_go")

    def test_cli_reads_evidence_and_exits_successfully(self):
        process = subprocess.run([sys.executable, str(ROOT / "check_pilot.py"), str(ROOT / "demo-pilot-evidence.json")],
                                 capture_output=True, text=True, check=False)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout)["result"], "rehearsal_passed")


if __name__ == "__main__":
    unittest.main()
