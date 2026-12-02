# Microsoft tenant validation

The repository contains a runnable local reference and build instructions. Use an authorized Microsoft development environment to build and validate the actual Power Apps, Power Automate, SharePoint, and Power BI components. The live validation is pending.

## 1. Confirm the sandbox

Record the development environment URL, test SharePoint site, Power BI test workspace, sandbox alert destination, and identity roles in the operator's internal validation record. Use separate test identities for the station reporter, dispatcher, assigned contractor, other contractor, supervisor, and reporting viewer. Confirm maker permissions, connector availability and applicable licensing with the tenant owner. [Microsoft Learn on developer environments](https://learn.microsoft.com/en-us/power-apps/maker/maker-create-environment)

Run the local preflight with Python 3.11 or later from the repository root.

```sh
python scripts/preflight.py
```

It exercises the SharePoint request plan, incident workflow, reporting, extraction, release, recovery, monitoring, pilot and handover. The test fixture for monitoring intentionally produces eight findings.

## 2. Build and capture evidence

Copy [tenant validation evidence](tenant-validation-evidence.csv) into the approved internal record. Rows begin as pending. Complete them in order and attach the object identifiers, results and timestamps listed below.

| Check | Build reference | Evidence to capture |
| --- | --- | --- |
| TV-01 Provision | [SharePoint setup](../02-incident-workflow/sharepoint/README.md) | Test site and three list IDs, required and unique fields verified, and two synthetic incidents confirmed. Check existing lists and IDs before rerunning setup. |
| TV-02 Report and assign | [Power Apps incident form](../02-incident-workflow/power-apps/README.md) · [Assignment flow](../02-incident-workflow/power-automate/README.md) | App and flow versions, incident ID, contractor, assignment time and deadline. Add capture of the permitted action and role. |
| TV-03 SLA and delivery | [Overdue workflow](../02-incident-workflow/power-automate/README.md) | On-time and late acknowledgement results, concurrent or repeated scan outcomes, unique escalation key, isolated destination and delivery outcome. Document the handling of an uncertain result before any retry. |
| TV-04 Repair | [Supervisor review](../02-incident-workflow/repair-review/README.md) | Return and resubmit one repair, then verify only the current approved revision can close it. Capture both decisions and the refused stale approval. |
| TV-05 Access | [Access cases](../04-production-engineering/release-readiness/access-cases.csv) | Actual app, flow, direct records, evidence and Power BI outcomes, including the other contractor and offboarded identity. |
| TV-06 Reporting | [Power BI build](../03-reporting-and-ai/contractor-performance/README.md) | Reconciled dashboard counts, refresh result, source watermark, and authorized viewer test. Distinguish refresh success from source data freshness. |
| TV-07 Document extraction | [AI Builder evaluation](../03-reporting-and-ai/repair-report-extraction/README.md) | If extraction is in the approved pilot scope, capture model version, field scores and human-review outcomes. Otherwise record the scope decision and keep extraction disabled. |
| TV-08 Support and recovery | [Monitoring](../04-production-engineering/monitoring/README.md) · [Recovery rehearsal](../04-production-engineering/recovery-rehearsal/README.md) | Failed-flow and stale-report detection, timed isolated restore, reconciliation, and retry safeguard outcome. |
| TV-09 Pilot decision | [Pilot plan](../05-controlled-pilot/README.md) | Completed user acceptance tests, migration comparison, release and fallback evidence, and signed operator decision. |
| TV-10 Launch decision | [Launch and handover](../06-launch-and-handover/README.md) | Candidate hash and target bindings, approvals, cutover smoke checks, rollback decision if needed, and support acceptance. |

Use a controlled boundary-time test for the exact acknowledgement deadline. Capture the timestamp used by the flow. Schedule live notification checks relative to the sandbox clock and use sandbox recipients.

## 3. Advance the release in order

Keep pending checks and exceptions visible. Record pass, fail, or an approved out-of-scope decision with the evidence reference and reviewer. Technical validation in the sandbox precedes the pilot decision. Pilot acceptance precedes cutover. The runbooks describe how to carry evidence into each gate.

The exported files and completed validation record belong in the authorized tenant or release system. The GitHub checklist and examples use synthetic data.
