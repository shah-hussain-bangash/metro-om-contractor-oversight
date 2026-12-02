import tempfile
import unittest
from pathlib import Path

from sharepoint.plan_requests import SEED, build_plan


class SharePointPlanTests(unittest.TestCase):
    def test_plan_has_three_distinct_lists_and_two_incident_seeds(self):
        plan = build_plan()
        lists = plan["create_lists"]
        self.assertEqual([row["name"] for row in lists], ["incidents", "escalations", "repairEvidence"])
        self.assertEqual(len({row["body"]["displayName"] for row in lists}), 3)
        seeds = plan["seed_incidents_after_schema_verification"]
        self.assertEqual([row["body"]["fields"]["IncidentId"] for row in seeds], ["INC-001", "INC-002"])
        fields = {column["name"] for column in lists[0]["body"]["columns"]} | {"Title"}
        self.assertTrue(all(row["body"]["fields"].keys() <= fields for row in seeds))

    def test_unique_indexed_keys_for_all_three_lists(self):
        for row, name in zip(build_plan()["create_lists"], ("IncidentId", "EventKey", "EvidenceKey"), strict=True):
            field = next(column for column in row["body"]["columns"] if column["name"] == name)
            self.assertTrue(field["required"])
            self.assertTrue(field["enforceUniqueValues"])
            self.assertTrue(field["indexed"])

    def test_pins_requests_to_graph_and_explicit_ids(self):
        guid = "12345678-1234-1234-1234-123456789012"
        plan = build_plan(f"demo.sharepoint.com,{guid},{guid}", guid)
        url = plan["seed_incidents_after_schema_verification"][0]["url"]
        self.assertEqual(url, f"https://graph.microsoft.com/v1.0/sites/demo.sharepoint.com,{guid},{guid}/lists/{guid}/items")
        with self.assertRaises(ValueError):
            build_plan("https://other.example")

    def test_rejects_duplicate_incidents_and_non_utc_fixture(self):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary) / "incidents.csv"
            original = SEED.read_text(encoding="utf-8")
            fixture.write_text(original.replace("INC-002", "INC-001"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unique"):
                build_plan(seed=fixture)
            fixture.write_text(original.replace("05:00:00Z", "05:00:00"), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "UTC"):
                build_plan(seed=fixture)
