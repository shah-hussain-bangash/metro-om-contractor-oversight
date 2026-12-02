# Metro O&M Contractor Oversight

![Concept illustration of maintenance engineers reviewing an inspection checklist at a metro station](./docs/images/metro-operations-cover.webp)

*Concept illustration for the fictional Station A demo.*

A portfolio project for tracking metro maintenance incidents, contractor response deadlines and repair approvals. O&M means operations and maintenance. The demo uses a fictional station, contractor and asset.

**Status** · All six phases have portfolio deliverables, including a synthetic launch and handover rehearsal. Live Microsoft tenant validation, pilot sign-off and production launch are pending.

[End-to-end production plan](docs/PRODUCTION-PLAN.md)

[Download the Metro O&M local setup ZIP](downloads/Metro-OM-Local-Setup.zip)

[Run the interactive dashboard](local-demo/README.md) · [Read the Mac browser test results](docs/LOCAL-BROWSER-VALIDATION.md)

## Dashboard and architecture

![Station A dashboard after an overdue acknowledgement triggered one escalation](docs/images/station-a-dashboard.webp)

*Local demo in Chrome on macOS. The scan result and incident totals use synthetic records.*

![Planned Metro workflow from Power Apps through Power Automate and SharePoint to Power BI](docs/images/tenant-architecture.webp)

*Planned Microsoft tenant design. The canvas app also connects to the SharePoint incident list. See the [production plan](docs/PRODUCTION-PLAN.md#2-solution-architecture) for deployment details.*

## Run the local preflight

From the repository root with Python 3.11 or later

```sh
python scripts/preflight.py
```

This runs the test suites and ten synthetic checks. Use the [Microsoft tenant validation guide](docs/TENANT-VALIDATION.md) to provision the sandbox and collect live evidence.

## Build order

| Phase | Start here | Status |
| --- | --- | --- |
| 01 Foundations | [Roles, SharePoint fields, acceptance cases](01-foundations/README.md) · [Fictional incident CSV](01-foundations/incidents.csv) | Available |
| 02 Incident workflow | [Local demo](02-incident-workflow/README.md) · [02A SharePoint setup](02-incident-workflow/sharepoint/README.md) · [02B Power Apps incident form](02-incident-workflow/power-apps/README.md) · [02C Assignment and SLA](02-incident-workflow/power-automate/README.md) · [02D Repair evidence and review](02-incident-workflow/repair-review/README.md) | Local workflow, schema, escalation and repair review checks passed. Tenant build pending. |
| 03 Reporting and AI | [03A Contractor performance reporting](03-reporting-and-ai/contractor-performance/README.md) · [03B Repair report extraction and evaluation](03-reporting-and-ai/repair-report-extraction/README.md) · [03C SLA breach risk](03-reporting-and-ai/sla-risk/README.md) | Local KPI, extraction and risk evaluation verified. Power BI and AI Builder validation pending. |
| 04 Production engineering | [04A Access and release readiness](04-production-engineering/release-readiness/README.md) · [04B Recovery rehearsal](04-production-engineering/recovery-rehearsal/README.md) · [04C Monitoring and failure drills](04-production-engineering/monitoring/README.md) | Local release, recovery and monitoring drills passed. Tenant rehearsal pending. |
| 05 Controlled pilot | [Pilot plan and acceptance cases](05-controlled-pilot/README.md) | Synthetic decision rehearsal passed. Tenant acceptance and owner approval pending. |
| 06 Launch and handover | [Cutover and support runbook](06-launch-and-handover/README.md) · [Production acceptance checklist](docs/PRODUCTION-PLAN.md#6-production-acceptance-checklist) | Synthetic launch and handover verified locally. Live approvals and deployment pending. |

## First workflow

1. Station staff report a broken escalator.
2. The maintenance contractor receives the assignment and records when they acknowledge it.
3. The demo uses a two-hour response deadline. If the contractor misses it, the workflow escalates the incident to a supervisor.
4. The contractor submits repair evidence. A supervisor approves the current revision to close the incident or returns it with feedback.
5. A dashboard reports open incidents, response times and missed deadlines.

The two-hour deadline is a fictional demo rule.

## Planned tools

| Tool | Purpose |
| --- | --- |
| Power Apps | Submit an incident, acknowledge it and review the repair. |
| SharePoint List | Store the incident, asset, contractor, timestamps and review status. |
| Power Automate | Notify the supervisor when a response is overdue and route repair evidence for review. |
| Power Query and Power BI | Prepare the records and show response times, overdue incidents and closure status. |

## First milestone

Use one fictional incident at **Station A** on **Escalator ESC-01**. Report it at **9:00 AM**. Verify that an acknowledgement before **11:00 AM** avoids escalation and that no acknowledgement by the deadline triggers one escalation. Then verify that repair evidence goes to a supervisor before the incident closes.

Start with the incident form, the SharePoint list and the overdue alert. Add reporting after the incident workflow passes its checks.
