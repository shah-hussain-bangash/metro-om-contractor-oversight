import json
import subprocess
import sys
import unittest
from pathlib import Path

from monitor import Finding, inspect


ROOT = Path(__file__).resolve().parent


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "failure-drill.json").read_text(encoding="utf-8"))

    def test_drill_classifies_eight_findings_with_original_escalation_keys(self):
        self.assertEqual(inspect(self.data), [
            Finding("ALERT_DELIVERY_FAILED", "INC-006:ack:1"),
            Finding("ALERT_DELIVERY_UNKNOWN", "INC-004:ack:1"),
            Finding("ALERT_PENDING_TOO_LONG", "INC-003:ack:1"),
            Finding("ALERT_SENT_LATE", "INC-005:ack:1"),
            Finding("ESCALATION_MISSING", "INC-002:ack:1"),
            Finding("FLOW_FAILED", "overdue-scan"),
            Finding("FLOW_SUCCESS_STALE", "repair-review-watchdog"),
            Finding("REPORT_DATA_STALE", "contractor-performance"),
        ])

    def test_exact_alert_and_freshness_limits_are_clear(self):
        self.data["incidents"] = [self.data["incidents"][0], self.data["incidents"][-1]]
        self.data["incidents"][1]["AcknowledgementDueAtUtc"] = "2027-01-12T08:50:00Z"
        self.data["escalations"] = self.data["escalations"][-1:]
        for flow in self.data["flows"]:
            flow.update(last_attempt_status="Succeeded", last_success_utc="2027-01-12T08:45:00Z")
        for report in self.data["reports"]:
            report.update(last_success_utc="2027-01-12T07:00:00Z", data_watermark_utc="2027-01-12T07:00:00Z")
        self.assertEqual(inspect(self.data), [])

    def test_no_alert_finding_while_missing_reservation_is_in_grace_period(self):
        self.data["incidents"][1]["AcknowledgementDueAtUtc"] = "2027-01-12T08:50:00Z"
        self.assertNotIn(Finding("ESCALATION_MISSING", "INC-002:ack:1"), inspect(self.data))

    def test_missing_signal_and_failed_refresh_are_independent_findings(self):
        self.data["flows"].pop()
        self.data["reports"][0].update(last_attempt_status="Failed", last_success_utc=None)
        findings = inspect(self.data)
        self.assertIn(Finding("FLOW_TELEMETRY_MISSING", "repair-review-watchdog"), findings)
        self.assertIn(Finding("REPORT_REFRESH_FAILED", "contractor-performance"), findings)
        self.assertIn(Finding("REPORT_REFRESH_SUCCESS_STALE", "contractor-performance"), findings)
        self.data["reports"].clear()
        self.assertIn(Finding("REPORT_TELEMETRY_MISSING", "contractor-performance"), inspect(self.data))

    def test_invalid_confirmation_and_duplicate_ledger_keys_fail_validation(self):
        entry = self.data["escalations"][-1]
        entry["DeliveryConfirmedAtUtc"] = "2027-01-12T09:01:00Z"
        with self.assertRaisesRegex(ValueError, "later than the snapshot"):
            inspect(self.data)
        self.data["escalations"].append(entry.copy())
        with self.assertRaisesRegex(ValueError, "duplicate EventKey"):
            inspect(self.data)

    def test_cli_outputs_findings_and_exits_nonzero(self):
        result = subprocess.run([sys.executable, str(ROOT / "monitor.py"), str(ROOT / "failure-drill.json")],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["result"], "attention_required")


if __name__ == "__main__":
    unittest.main()
