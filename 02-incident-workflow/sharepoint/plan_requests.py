"""Print SharePoint setup requests for review. Runs offline and needs no credentials."""
import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

GRAPH = "https://graph.microsoft.com/v1.0"
SCHEMA = Path(__file__).with_name("lists.json")
SEED = Path(__file__).resolve().parents[2] / "01-foundations" / "incidents.csv"
FIELDS = ("IncidentId", "Title", "Station", "AssetId", "Severity", "ReportedAtUtc", "Status")


def normalize_site(value: str) -> str:
    hostname, *identifiers = value.split(",")
    if len(identifiers) != 2 or not re.fullmatch(r"[a-z0-9-]+\.sharepoint\.com", hostname, re.IGNORECASE):
        raise ValueError("Use a Graph site ID in the form tenant.sharepoint.com,site-guid,web-guid.")
    return ",".join([hostname.lower(), *(str(UUID(identifier)) for identifier in identifiers)])


def read_seed(path: Path, choices: dict[str, set[str]]) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected incident CSV header.")
        rows = list(reader)

    known_ids = set()
    for row in rows:
        if None in row or any(not value or not value.strip() for value in row.values()):
            raise ValueError("Each incident row must contain all required fields.")
        identifier = row["IncidentId"]
        if not re.fullmatch(r"INC-\d{3}", identifier) or identifier in known_ids:
            raise ValueError("Incident IDs must be unique and use the fixture format INC-000.")
        known_ids.add(identifier)
        timestamp = row["ReportedAtUtc"]
        if not timestamp.endswith("Z"):
            raise ValueError("Use UTC timestamps with a trailing Z.")
        datetime.fromisoformat(timestamp)
        if row["Severity"] not in choices["Severity"] or row["Status"] != "Reported":
            raise ValueError("Seed records need a known severity and Reported status.")
    if not rows:
        raise ValueError("Add at least one synthetic incident.")
    return rows


def build_plan(site_id: str | None = None, incident_list_id: str | None = None,
               seed: Path = SEED) -> dict:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    site_segment = quote(normalize_site(site_id), safe=",") if site_id else "{site-id}"
    list_segment = str(UUID(incident_list_id)) if incident_list_id else "{incident-list-id}"
    collection = f"{GRAPH}/sites/{site_segment}/lists"
    choices = {column["name"]: set(column["choice"]["choices"])
               for column in schema["incidents"]["columns"] if "choice" in column}
    rows = read_seed(seed, choices)
    return {
        "create_lists": [
            {"name": name, "method": "POST", "url": collection, "body": definition}
            for name, definition in schema.items()
        ],
        "seed_incidents_after_schema_verification": [
            {"method": "POST", "url": f"{collection}/{list_segment}/items", "body": {"fields": row}}
            for row in rows
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site-id", help="Optional Microsoft Graph site ID")
    parser.add_argument("--incident-list-id", help="Optional ID returned when the incident list is created")
    args = parser.parse_args()
    try:
        print(json.dumps(build_plan(args.site_id, args.incident_list_id), indent=2))
    except ValueError as error:
        parser.error(str(error))
