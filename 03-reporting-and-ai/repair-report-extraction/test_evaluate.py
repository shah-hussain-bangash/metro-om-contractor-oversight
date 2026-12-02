import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evaluate import FIXTURES, MIN_CONFIDENCE, Prediction, assess, evaluate, extract_baseline


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
        self.clean = self.cases[0]

    def test_baseline_detects_known_limits_and_never_sends_incorrect_drafts(self):
        result = evaluate(self.cases)
        saved = json.loads(FIXTURES.with_name("baseline-results.json").read_text(encoding="utf-8"))
        self.assertEqual(result, saved)
        self.assertEqual(result["exact_documents"], 8)
        self.assertEqual(result["matched_routes"], 8)
        self.assertEqual(result["unsafe_ready"], 0)
        actual = {case["case"]: case["issues"] for case in result["cases"]}
        self.assertEqual(actual["unfamiliar_label"], ["work_summary:missing"])
        self.assertEqual(actual["wrong_asset"], ["asset_id:record_mismatch"])
        self.assertEqual(actual["conflicting_asset"], ["asset_id:conflicting_candidates"])
        self.assertEqual(actual["bad_timestamp"], ["completed_at_utc:invalid_timestamp"])
        self.assertEqual(actual["future_completion"], ["completed_at_utc:outside_incident_window"])
        self.assertEqual(actual["stale_revision"], ["repair_revision:stale"])
        self.assertFalse(actual["explicit_offset"])

    def test_confidence_boundary_missing_invalid_and_low_scores(self):
        predictions = {field: Prediction(value, MIN_CONFIDENCE) for field, value in self.clean["labels"].items()}
        self.assertEqual(assess(predictions, self.clean["context"], require_confidence=True)[0],
                         "ready_for_supervisor")
        for confidence in (None, float("nan"), float("inf"), -0.1, 1.1, "0.9", True, 0.79):
            with self.subTest(confidence=confidence):
                predictions["work_summary"] = Prediction("Synthetic test.", confidence)
                route, issues = assess(predictions, self.clean["context"], require_confidence=True)
                self.assertEqual(route, "manual_correction")
                self.assertTrue(issues[0].startswith("work_summary:"))

    def test_does_not_accept_closed_incident_or_conflicting_incident_id(self):
        predictions, conflicts = extract_baseline(self.clean["document"] + "\nIncident ID: INC-001")
        route, issues = assess(predictions, self.clean["context"] | {"incident_status": "Closed"},
                               require_confidence=False, conflicts=conflicts)
        self.assertEqual(route, "manual_correction")
        self.assertEqual(issues, ["incident_status:not_in_review", "incident_id:conflicting_candidates"])

    def test_provider_cli_flags_high_confidence_hallucination(self):
        payload = {}
        for case in self.cases:
            predictions, _ = extract_baseline(case["document"])
            payload[case["id"]] = {
                field: {"value": prediction.value, "confidence": 0.95}
                for field, prediction in predictions.items()
            }
        payload["clean"]["work_summary"]["value"] = "Invented replacement of the drive."
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "predictions.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            run = subprocess.run([sys.executable, str(FIXTURES.with_name("evaluate.py")), "--predictions", str(path)],
                                 capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(json.loads(run.stdout)["unsafe_ready"], 1)


if __name__ == "__main__":
    unittest.main()
