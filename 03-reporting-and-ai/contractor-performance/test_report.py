import subprocess
import sys
import unittest
from datetime import datetime
from pathlib import Path

from report import DEMO_CUTOFF, build_snapshot, demo_cases, summarize


class ReportingTests(unittest.TestCase):
    def test_reconciles_sample_to_manually_counted_outcomes(self):
        rows = build_snapshot(demo_cases(), DEMO_CUTOFF)
        self.assertEqual([row.sla_outcome for row in rows],
                         ["On time", "Late", "Overdue open", "Pending", "Unassigned"])
        self.assertEqual(summarize(rows), {
            "incidents": 5, "open_incidents": 3, "overdue_open": 1,
            "acknowledgement_breaches": 2, "on_time_acknowledgements": 1,
            "sla_eligible": 3, "on_time_rate": 1 / 3,
            "median_response_minutes": 122.5, "median_approved_review_minutes": 6,
        })
        contractors = [row for row in rows if row.contractor_id == "demo-mobility"]
        self.assertEqual(summarize(contractors)["on_time_rate"], 0)
        self.assertIsNone(summarize(contractors)["median_response_minutes"])
        self.assertIsNone(summarize([rows[-1]])["on_time_rate"])

    def test_snapshot_excludes_future_acknowledgements_assignments_and_closures(self):
        cases = list(demo_cases())
        at_deadline = datetime.fromisoformat("2027-01-11T07:00:00+00:00")
        rows = build_snapshot(cases, at_deadline)
        self.assertEqual(len(rows), 2)
        self.assertEqual([row.sla_outcome for row in rows], ["On time", "Pending"])
        self.assertIsNone(rows[1].response_minutes)
        after_return = datetime.fromisoformat("2027-01-11T07:30:00+00:00")
        row = build_snapshot(cases, after_return)[1]
        self.assertIsNone(row.closed_utc)
        self.assertIsNone(row.approved_review_minutes)
        self.assertEqual(build_snapshot(cases, DEMO_CUTOFF)[1].approved_review_minutes, 2)
        before_assignment = datetime.fromisoformat("2027-01-12T07:59:59+00:00")
        self.assertEqual(build_snapshot(cases, before_assignment)[3].sla_outcome, "Unassigned")

    def test_rejects_naive_cutoff_and_duplicate_ids(self):
        cases = list(demo_cases())
        with self.assertRaisesRegex(ValueError, "UTC"):
            build_snapshot(cases, DEMO_CUTOFF.replace(tzinfo=None))
        with self.assertRaisesRegex(ValueError, "unique"):
            build_snapshot(cases + cases[:1], DEMO_CUTOFF)

    def test_checked_in_csv_matches_the_cli_export(self):
        folder = Path(__file__).resolve().parent
        actual = subprocess.check_output([sys.executable, str(folder / "report.py"), "--format", "csv"])
        self.assertEqual(actual.decode().splitlines(), (folder / "demo-snapshot.csv").read_text().splitlines())


if __name__ == "__main__":
    unittest.main()
