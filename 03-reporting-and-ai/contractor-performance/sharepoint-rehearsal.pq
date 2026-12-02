let
    SnapshotUtc = #datetimezone(2027, 1, 12, 9, 0, 0, 0, 0),
    At = (hour as number, minute as number) as datetime => #datetime(2027, 1, 12, hour, minute, 0),
    Incidents = #table(
        {"IncidentId", "ContractorId", "Station", "AssetId", "ReportedAtUtc", "AssignedAtUtc",
            "AcknowledgementDueAtUtc", "AcknowledgedAtUtc", "ClosedAtUtc", "RepairRevision"},
        {
            {"INC-101", "demo-contractor", "Station A", "ESC-01", At(5, 0), At(5, 0), At(7, 0), At(7, 0), At(8, 0), 2},
            {"INC-102", "demo-contractor", "Station A", "ESC-02", At(5, 0), At(5, 0), At(7, 0), null, null, 0},
            {"INC-103", "demo-contractor", "Station A", "ESC-03", At(8, 0), At(8, 0), At(10, 0), null, null, 0}
        }
    ),
    Repairs = #table({"IncidentId", "RepairRevision", "ReviewStatus", "SubmittedAtUtc", "ReviewedAtUtc"}, {
        {"INC-101", 1, "Returned", At(7, 10), At(7, 20)},
        {"INC-101", 2, "Approved", At(7, 50), At(8, 0)}
    }),
    Results = BuildMetroIncidents(Incidents, Repairs, SnapshotUtc),
    Closed = Results{[incident_id = "INC-101"]},
    Verified = if Table.RowCount(Results) = 3 and Closed[sla_outcome] = "On time"
        and Closed[response_minutes] = 120 and Closed[approved_review_minutes] = 10
        and Results{[incident_id = "INC-102"]}[sla_outcome] = "Overdue open"
        and Results{[incident_id = "INC-103"]}[sla_outcome] = "Pending"
        then Results else error "The SharePoint reporting rehearsal did not match the expected results."
in
    Verified
