# 01 · Foundations

Practice with one fictional station, one escalator and one maintenance contractor. The [incident dataset](incidents.csv) contains two separate cases for comparing SLA outcomes.

## Workflow and roles

| Step | Role | Result |
| --- | --- | --- |
| Report | Station staff | A new incident identifies the station and asset. |
| Assign | Dispatcher | The incident is assigned to a contractor and the response deadline starts. |
| Acknowledge | Assigned contractor | The application records the response timestamp. |
| Submit repair | Assigned contractor | Notes are recorded under a new repair revision. |
| Review | Supervisor | Approve the current revision to close the incident, or return it for a revised submission. |

The demo deadline is two hours from assignment. Assigning at 09:00 Dubai time gives a deadline of 11:00. An acknowledgement at 11:00 is on time. A later acknowledgement or the first overdue scan records one escalation event for the incident. Later scans and responses reuse that result. Times are stored in UTC. These are fictional demo rules.

## SharePoint list fields

| Field | Type | Purpose |
| --- | --- | --- |
| IncidentId | Text, unique | Stable incident reference. |
| Title | Text | Brief fault description. |
| Station, AssetId | Text | Location and equipment reference. |
| Severity, Status | Choice | Priority and workflow state. |
| ReportedAtUtc | Date and time | When staff reported the issue. |
| ContractorId | Text | Contractor assigned to the incident. |
| AssignedAtUtc, AcknowledgementDueAtUtc, AcknowledgedAtUtc | Date and time | Timeline used to evaluate response deadlines. |
| EscalatedAtUtc | Date and time | When the first overdue event was recorded. |
| RepairNotes, RepairRevision | Multiple lines of text, whole number | Evidence summary and review version. |
| ClosedAtUtc | Date and time | When the supervisor approved closure. |

The CSV seeds the first six named columns plus `Status`. If you import it, check the inferred field types and configure unique IDs and choices before building flows. Add the remaining fields explicitly. Keep fictional IDs and data in the demo. [Create a list from CSV](https://support.microsoft.com/en-us/sharepoint/lists/data-and-lists/create-a-list-based-on-a-spreadsheet)

## Acceptance cases

| Case | Expected result |
| --- | --- |
| INC-001 acknowledges exactly at the deadline | On time. Zero escalations. |
| INC-002 remains unacknowledged after the deadline | One escalation even when the scan is repeated. |
| A different contractor opens the workflow | Their update is rejected. |
| Supervisor reviews an old repair revision | Review is rejected until the current revision is reviewed. |
| Supervisor returns the evidence | The contractor can submit a new revision, and the incident stays open. |
