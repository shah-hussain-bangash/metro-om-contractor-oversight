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

Use the [incident and repair evidence schema](../../02-incident-workflow/sharepoint/lists.json) as the field map. Preserve one row per incident. Join the approved evidence on incident ID and the approved revision before computing review minutes. Reconcile total rows, null timestamps and every unmatched closure before publishing. Use one UTC cutoff across both inputs. The demo supports one assignment and one closure per incident. Reassignment and reopening need lifecycle history to reconstruct prior snapshots.

The Python export and KPI reconciliation are verified locally. Power Query and DAX are supplied as build assets. Import, visual rendering, SharePoint refresh and viewer authorization require Power BI and tenant validation.
