# 03A · Contractor performance reporting

Track open incidents, missed acknowledgement deadlines and repair review turnaround using the Phase 02 workflow. The synthetic sample covers two stations, two contractors and an unassigned incident.

## 1. Run the report

From the repository root with Python 3.11 or later

```sh
python 03-reporting-and-ai/contractor-performance/report.py
python 03-reporting-and-ai/contractor-performance/report.py --as-of 2027-01-12T09:00:00Z --format csv
python -m unittest discover -s 03-reporting-and-ai/contractor-performance -v
```

The default output includes overall and per-contractor results. The CSV contains one row per incident at the requested UTC cutoff. [Download the sample CSV](demo-snapshot.csv).

## 2. Reconcile the measures

The default snapshot is **12 January 2027 at 09:00 UTC**. It includes incidents reported up to and including that time. The date filter in the report refers to incident report time, and every row carries the snapshot timestamp.

| Measure | Calculation | Sample |
| --- | --- | ---: |
| Reported incidents | Incidents in scope | 5 |
| Open incidents | Incidents without a closure recorded by the cutoff, including unassigned work | 3 |
| Overdue open | Acknowledgement deadline passed with no acknowledgement by the cutoff | 1 |
| Acknowledgement breaches | Late acknowledgements plus overdue open cases | 2 |
| On-time rate | On-time acknowledgements divided by on-time acknowledgements plus all breaches | 1 / 3 (33.3%) |
| Median acknowledgement response | Minutes from assignment to acknowledgement on acknowledged incidents | 122.5 min |
| Median approved repair review | Minutes from submission of the approved revision to supervisor approval | 6 min |

`INC-001` is acknowledged exactly at the deadline. `INC-002` is acknowledged late and closes after its second repair revision. `INC-003` is overdue without an acknowledgement. `INC-004` is still within its deadline and `INC-005` is unassigned.

An assigned incident with no acknowledgement becomes overdue after its deadline. Pending and unassigned incidents are excluded from the SLA denominator. A zero denominator yields a blank rate. Missing durations are excluded from medians. Returned repair revisions remain in the incident audit trail.

## 3. Build the Power BI report

1. Save the sample CSV locally. In Power BI Desktop, open Power Query and create a text parameter named `SnapshotCsvPath` containing its full path. Create a blank query named `Incidents`, paste the [Power Query transformation](snapshot.pq) into Advanced Editor, then apply the query. It converts the timestamp columns to UTC date-times and preserves blank numeric fields. [Text/CSV connector](https://learn.microsoft.com/power-query/connectors/text-csv)
2. Create the [DAX measures](measures.dax) in order, one at a time. Format **On-time rate** as a percentage. [DAX median behavior](https://learn.microsoft.com/en-us/dax/median-function-dax)
3. Add cards for open incidents, overdue open, on-time rate, median response and median approved review. Add a contractor matrix with the counts and SLA denominator. Add incident details with station, asset, deadline and SLA outcome. Use contractor, station and report date slicers. Display the UTC snapshot timestamp.
4. Compare the cards with the sample table above. Filter to `demo-mobility` and expect two open incidents, one overdue and a 0% on-time rate. Filter to `Unassigned` and expect one open incident and a blank rate.

## 4. Connect a tenant data source

1. Create a blank query named `BuildMetroIncidents`. Paste [the transformation function](build-incidents.pq) into Advanced Editor. Run the [in-memory rehearsal query](sharepoint-rehearsal.pq) in a separate blank query. It checks three incidents, the exact deadline boundary and a ten-minute review on the approved second revision. Keep the rehearsal query out of the published model.
2. In the development sandbox, verify the [incident and repair list schema](../../02-incident-workflow/sharepoint/lists.json). Create text parameters `MetroSiteUrl`, `MetroIncidentListId` and `MetroRepairListId`. Use the test site's root URL and the two list IDs shown in the connector's navigation table. Confirm the columns use the names in the transformation and its timestamp values are UTC. If the connector represents a timestamp without a zone, confirm it is already UTC before continuing. [SharePoint Online list connector](https://learn.microsoft.com/en-us/power-query/connectors/sharepoint-online-list)
3. Replace the `Incidents` query in a sandbox copy of the report with the [SharePoint source query](incidents-sharepoint.pq). Sign in with the approved read identity. Inspect the query for row errors and reconcile counts and durations against the source before publishing. A closed incident must match exactly one approved repair at its current revision, and the review timestamp must match the stored closure.
4. Capture the refresh result, the cutoff shown on the report and examples of an on-time, overdue and closed incident. Verify access as a designated report viewer. See [TV-06 in tenant validation](../../docs/TENANT-VALIDATION.md#2-build-and-capture-evidence).

The query uses one UTC cutoff per evaluation and preserves the existing DAX column contract. This demo assumes a single assignment and closure per incident. Historical snapshots after reassignment or reopening need lifecycle history.

The Python export and KPI reconciliation are verified locally. The Power Query rehearsal and SharePoint connector still need execution in Power BI. Visual rendering, scheduled refresh and viewer authorization remain tenant checks.
