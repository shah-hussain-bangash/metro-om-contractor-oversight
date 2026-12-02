# 04C · Monitoring and failure drills

Detect missing and delayed contractor alerts, failed or silent flows, and stale contractor performance data. The local monitor reads a synthetic snapshot and produces findings with stable references. Its only output is JSON.

## 1. Run the synthetic drill

From the repository root with Python 3.11 or later

```sh
python 04-production-engineering/monitoring/monitor.py 04-production-engineering/monitoring/failure-drill.json
python -m unittest discover -s 04-production-engineering/monitoring -v
```

The [fixture](failure-drill.json) produces eight findings. Exit code 0 means the input showed no findings, 1 means attention is required, and 2 means input validation failed.

| Drill case | Findings |
| --- | --- |
| Overdue incidents and notification delivery | One missing reservation, one long-pending alert, one failed alert, one uncertain outcome and one confirmed late delivery |
| Cloud flows | One failed scan and one watchdog with no successful run |
| Contractor performance report | One stale data snapshot despite a successful refresh |

## 2. Define the monitoring signals

| Signal | Demo limit and source |
| --- | --- |
| Alert delivery | 10 minutes from acknowledgement deadline to confirmed delivery. The monitor reuses the [Phase 02C overdue rule](../../02-incident-workflow/power-automate/README.md) and its stable escalation key. Failed or uncertain delivery is flagged immediately. |
| Scheduled flow success | At least one successful run in the last 15 minutes for the overdue scanner and repair-review watchdog. Record the latest attempt status separately so a fresh earlier success cannot mask an explicit failure. |
| Report freshness | At most two hours since the latest successful refresh and since the source snapshot shown in the report. Check both timestamps. |

The limits are illustrative and flag age strictly beyond the limit. A tenant owner should align them with the scheduled cadence and service requirements. Use an independent schedule for the monitor so a failed flow cannot suppress its own check. Normalize run outcomes to `Succeeded`, `Failed`, `Running`, or `No runs`. Report failures and missing telemetry produce distinct findings.

Collect the incident cohort and corresponding escalation ledger for the same monitoring window. Preserve unresolved rows when the window advances. Populate `DeliveryConfirmedAtUtc` from trusted delivery telemetry when an alert reaches `Sent`. Phase 02C records status, so the timestamp requires an additional telemetry field or a correlated delivery record. For Power BI, obtain the data watermark from the dataset's source snapshot, separate from refresh completion. Advance it after a successful source read even when no records changed. [Power Automate run history](https://learn.microsoft.com/en-us/power-automate/fix-flow-failures) · [Power BI refresh history](https://learn.microsoft.com/en-us/power-bi/connect-data/refresh-scheduled-refresh)

## 3. Triage and verify recovery

| Finding | Owner and first action | Evidence of recovery |
| --- | --- | --- |
| Escalation missing or unmatched | Operations support reconciles the incident, deadline and escalation key against source records before attempting a repair. | Matching source and ledger entries or a reviewed reason for the discrepancy. |
| Alert pending, failed, uncertain or sent late | Flow owner checks the ledger, run history and destination. Verify an uncertain send with the delivery record before retrying. | Resolution linked to the original key and the confirmed delivery time or recorded exception. |
| Flow failed, silent or missing telemetry | Flow owner checks the schedule, connection and latest run. Run a sandbox check after correcting the cause. | A successful run and a fresh telemetry row. |
| Refresh failed or report data stale | Reporting owner checks the refresh and source snapshot. Refresh after the source catch-up is verified. | Successful refresh and a current source watermark shown in the report. |

Use the finding code and reference to correlate repeated scans with one support record. Keep original event keys for recovery. The local CLI neither sends nor retries an alert. Tenant monitoring, destination integration, and effective alert delivery need a separate rehearsal.
