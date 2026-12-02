import json
import unittest
from pathlib import Path

from escalation_plan import CONTRACT, assignment_fields, plan_escalation

PHASE = Path(__file__).resolve().parents[1]


class EscalationPlanTests(unittest.TestCase):
    def setUp(self):
        fixture = json.loads((PHASE / "power-automate" / "overdue-demo.json").read_text(encoding="utf-8"))
        self.incident = fixture["incident"]
        self.at = "2027-01-11T07:01:00Z"

    def test_assignment_calculates_the_fixture_deadline(self):
        fields = assignment_fields("DEMO-MAINTENANCE", self.incident["AssignedAtUtc"])
        self.assertEqual(fields["AcknowledgementDueAtUtc"], "2027-01-11T07:00:00+00:00")
        self.assertEqual(set(fields), set(CONTRACT["assignment"]["writes"]))

    def test_exact_deadline_waits_or_counts_acknowledgement_on_time(self):
        deadline = self.incident["AcknowledgementDueAtUtc"]
        self.assertEqual(plan_escalation(self.incident, set(), deadline)["decision"], "wait")
        self.incident.update(Status="Acknowledged", AcknowledgedAtUtc=deadline)
        self.assertEqual(plan_escalation(self.incident, set(), self.at)["decision"], "on time")

    def test_shared_key_reconciles_scan_and_late_acknowledgement(self):
        planned = plan_escalation(self.incident, set(), self.at)
        self.assertEqual(planned["decision"], "reserve escalation")
        key = planned["fields"]["EventKey"]
        self.assertEqual(key, "INC-002:ack:1")
        self.assertEqual(set(planned["fields"]), set(CONTRACT["escalation"]["writes"]))
        self.incident.update(Status="Acknowledged", AcknowledgedAtUtc=self.at)
        self.assertEqual(plan_escalation(self.incident, set(), self.at)["fields"]["EventKey"], key)
        self.assertEqual(plan_escalation(self.incident, {key}, self.at),
                         {"decision": "already recorded", "eventKey": key})

    def test_unassigned_and_invalid_deadlines_do_not_reserve_events(self):
        self.assertEqual(plan_escalation({"IncidentId": "INC-003", "Status": "Reported"},
                                         set(), self.at)["decision"], "unassigned")
        self.incident["AcknowledgementDueAtUtc"] = "2027-01-11T11:00:00+04:00"
        with self.assertRaisesRegex(ValueError, "UTC"):
            plan_escalation(self.incident, set(), self.at)

    def test_flow_fields_and_delivery_statuses_exist_in_sharepoint_schema(self):
        schema = json.loads((PHASE / "sharepoint" / "lists.json").read_text(encoding="utf-8"))
        for name, action in (("incidents", "assignment"), ("incidents", "acknowledgement"),
                             ("escalations", "escalation")):
            columns = {column["name"]: column for column in schema[name]["columns"]}
            self.assertTrue(set(CONTRACT[action]["writes"]) <= columns.keys() | {"Title"})
        statuses = columns["DeliveryStatus"]["choice"]["choices"]
        self.assertEqual(set(statuses), {CONTRACT["escalation"]["initialDeliveryStatus"],
                                         *CONTRACT["escalation"]["deliveryResults"]})
