import unittest
from datetime import datetime, timedelta, timezone

from run_demo import run
from workflow import Actor, Incident


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.start = datetime(2027, 1, 10, 5, tzinfo=timezone.utc)
        self.contractor = Actor("contractor", "demo-contractor")
        self.supervisor = Actor("supervisor", "demo-supervisor")
        self.incident = Incident("INC-TEST", "Escalator fault", "ESC-01",
                                 Actor("reporter", "demo-station"), self.start)
        self.incident.assign(Actor("dispatcher", "demo-desk"), self.contractor.identifier, self.start)

    def at(self, minutes):
        return self.start + timedelta(minutes=minutes)

    def test_exact_deadline_is_on_time(self):
        self.assertFalse(self.incident.scan_overdue(self.at(120)))
        self.incident.acknowledge(self.contractor, self.at(120))
        self.assertIsNone(self.incident.escalated_at)

    def test_repeated_overdue_scan_records_one_event(self):
        self.assertTrue(self.incident.scan_overdue(self.at(121)))
        self.assertFalse(self.incident.scan_overdue(self.at(122)))
        self.incident.acknowledge(self.contractor, self.at(123))
        self.assertEqual(sum(event.action == "SLA escalated" for event in self.incident.events), 1)

    def test_late_acknowledgement_records_breach_before_scan(self):
        self.incident.acknowledge(self.contractor, self.at(121))
        self.assertEqual(self.incident.escalated_at, self.at(121))
        self.assertFalse(self.incident.scan_overdue(self.at(122)))

    def test_another_contractor_cannot_acknowledge(self):
        with self.assertRaises(PermissionError):
            self.incident.acknowledge(Actor("contractor", "other"), self.at(30))
        self.assertEqual(self.incident.status, "Assigned")

    def test_supervisor_must_review_current_repair_revision(self):
        self.incident.acknowledge(self.contractor, self.at(30))
        self.incident.submit_repair(self.contractor, "First repair note", self.at(40), reference="EVIDENCE-1")
        self.incident.review(self.supervisor, 1, False, self.at(45), reason="Add a test result.")
        self.assertEqual(self.incident.status, "Acknowledged")
        self.assertIsNone(self.incident.closed_at)
        self.incident.submit_repair(self.contractor, "Revised repair note", self.at(50))
        with self.assertRaises(ValueError):
            self.incident.review(self.supervisor, 1, True, self.at(52))
        with self.assertRaises(PermissionError):
            self.incident.review(self.contractor, 2, True, self.at(52))
        self.assertEqual(self.incident.status, "Supervisor review")
        self.assertEqual(len(self.incident.review_history), 1)
        self.assertIsNone(self.incident.closed_at)
        self.incident.review(self.supervisor, 2, True, self.at(53))
        self.assertEqual(self.incident.status, "Closed")
        self.assertEqual(self.incident.closed_at, self.at(53))
        self.assertEqual(self.incident.repair_history[0].notes, "First repair note")
        self.assertEqual(self.incident.repair_history[0].reference, "EVIDENCE-1")
        self.assertEqual(self.incident.repair_history[1].notes, "Revised repair note")
        self.assertEqual([(decision.revision, decision.approved, decision.reason)
                          for decision in self.incident.review_history],
                         [(1, False, "Add a test result."), (2, True, "")])
        with self.assertRaises(ValueError):
            self.incident.review(self.supervisor, 2, True, self.at(54))
        self.assertEqual(len(self.incident.review_history), 2)
        self.assertEqual(self.incident.closed_at, self.at(53))

    def test_repair_submission_requires_assigned_contractor_and_notes(self):
        self.incident.acknowledge(self.contractor, self.at(30))
        with self.assertRaises(PermissionError):
            self.incident.submit_repair(Actor("contractor", "other"), "Notes", self.at(40))
        with self.assertRaises(ValueError):
            self.incident.submit_repair(self.contractor, " ", self.at(40))
        self.assertEqual(self.incident.repair_history, ())
        self.assertEqual(self.incident.revision, 0)
        self.assertEqual(self.incident.status, "Acknowledged")

    def test_repair_submitter_cannot_approve_with_supervisor_role(self):
        self.incident.acknowledge(self.contractor, self.at(30))
        self.incident.submit_repair(self.contractor, "Repair note", self.at(40))
        with self.assertRaises(PermissionError):
            self.incident.review(Actor("supervisor", self.contractor.identifier.upper()), 1, True, self.at(45))
        self.assertEqual(self.incident.status, "Supervisor review")
        self.assertEqual(self.incident.review_history, ())
        self.assertIsNone(self.incident.closed_at)

    def test_time_cannot_move_backward(self):
        with self.assertRaises(ValueError):
            self.incident.acknowledge(self.contractor, self.at(-1))
        self.assertEqual(self.incident.status, "Assigned")

    def test_csv_demo_runs_both_cases(self):
        rows = run()
        self.assertEqual([(row["incident"], row["status"], row["escalations"]) for row in rows],
                         [("INC-001", "Closed", 0), ("INC-002", "Closed", 1)])
        self.assertEqual([(review["revision"], review["approved"]) for review in rows[1]["repair_reviews"]],
                         [(1, False), (2, True)])
