import json
import unittest
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1]


class ReportFormBindingTests(unittest.TestCase):
    def setUp(self):
        self.form = json.loads((PHASE / "power-apps" / "field-bindings.json").read_text(encoding="utf-8"))
        self.schema = json.loads((PHASE / "sharepoint" / "lists.json").read_text(encoding="utf-8"))["incidents"]

    def test_report_form_matches_required_list_fields(self):
        self.assertEqual(self.form["list"], self.schema["displayName"])
        required = {field["name"] for field in self.schema["columns"] if field.get("required")} | {"Title"}
        bindings = self.form["fields"]
        self.assertEqual({field["column"] for field in bindings}, required)
        self.assertEqual(len(bindings), len(required))
        self.assertEqual(len({field["card"] for field in bindings}), len(required))

    def test_bound_types_and_initial_status_match_schema(self):
        columns = {field["name"]: field for field in self.schema["columns"]} | {"Title": {"text": {}}}
        for field in self.form["fields"]:
            self.assertIn(field["type"], columns[field["column"]])
        status = next(field for field in self.form["fields"] if field["column"] == "Status")
        self.assertEqual(status["default"], "Reported")
        self.assertIn(status["default"], columns["Status"]["choice"]["choices"])

    def test_only_intake_fields_are_reporter_inputs(self):
        fields = self.form["fields"]
        self.assertEqual({field["column"] for field in fields if field["source"] == "reporter"},
                         {"Title", "Station", "AssetId", "Severity"})
        self.assertEqual({field["column"] for field in fields if field["source"] == "generated"},
                         {"IncidentId", "ReportedAtUtc", "Status"})
