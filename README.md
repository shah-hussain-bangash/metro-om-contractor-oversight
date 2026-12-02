# Metro O&M Contractor Oversight

A portfolio project for tracking metro maintenance incidents, contractor response deadlines and repair approvals. O&M means operations and maintenance. The demo uses a fictional station, contractor and asset.

**Status** · Project scope documented. The Power Platform implementation and tests are planned.

[End-to-end production plan](docs/PRODUCTION-PLAN.md)

## First workflow

1. Station staff report a broken escalator.
2. The maintenance contractor receives the assignment and records when they acknowledge it.
3. The demo uses a two-hour response deadline. If the contractor misses it, the workflow escalates the incident to a supervisor.
4. The contractor submits repair notes. The supervisor reviews the work and closes the incident.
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
