# 02A · SharePoint setup and Power Platform build

The [list definitions](lists.json) and [request planner](plan_requests.py) prepare three lists for a fictional sandbox. `Metro Incident Demo` stores work and its deadlines. `Metro Escalation Demo` logs each overdue event and its delivery outcome. `Metro Repair Evidence Demo` stores each repair revision and its review outcome.

## 1. Review the setup offline

From the repository root, run the planner with Python 3.11 or later.

```sh
python 02-incident-workflow/sharepoint/plan_requests.py
```

The output contains three list-creation requests and two incident seed requests. You can supply `--site-id` and `--incident-list-id` to fill in the destination placeholders. The planner prints requests offline.

## 2. Provision in an approved development site

1. Use a test SharePoint site with synthetic data and approved access for the people testing the workflow. Check whether lists with these names already exist before creating anything.
2. Create any missing lists in Microsoft Lists from the definitions, or have an authorized administrator run the matching create-list requests and record the returned IDs. The generic list template already supplies `Title`. [Microsoft Graph list creation](https://learn.microsoft.com/en-us/graph/api/list-create)
3. Verify field names, choice values, date-and-time types and uniqueness on `IncidentId` in the incident list, `EventKey` in the escalation list and `EvidenceKey` in the repair evidence list. The flow and seed requests depend on the internal field names. Record any differences from the schema.
4. Use the two seed requests with the verified incident list ID, or enter the sample rows into the newly created list. Reconcile exactly two incident IDs and empty escalation and repair evidence lists before activating a workflow. Use seed times relative to the scheduled test when rehearsing live overdue scans. [Microsoft Graph list items](https://learn.microsoft.com/en-us/graph/api/listitem-create)

## 3. Build the Power Apps screens

Connect a canvas app to `Metro Incident Demo`. Start with the report form and list view. Then add the dispatcher, contractor and supervisor actions below. [Connect Power Apps to SharePoint](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/connections/connection-sharepoint-online)

| Screen | Fields and actions | Expected result |
| --- | --- | --- |
| Report | Title, station, asset, severity, and reported time | Saves one incident with a new ID and `Reported` status. |
| Assign | Select a contractor and record assignment time | Sets `Assigned` and calculates the two-hour deadline. |
| Contractor | Acknowledge assigned work and submit repair notes | Records the response timestamp. A repair submission advances its revision and enters review. |
| Supervisor | Open current repair revision, approve or return it | Approval records the closure time. Returning evidence leaves the incident open for a revised submission. |

Use role-based test accounts and enforce list access separately. Hiding a button is a user-interface decision. Keep the first SharePoint demo internal with fictional users until record, attachment and report permissions have been validated for contractors.

## 4. Build the overdue flow

1. Add a scheduled flow to check assigned incidents after the acknowledgement deadline. Re-read each incident immediately before planning an escalation. An acknowledgement at the deadline is on time. If a late acknowledgement arrives before the scan, the acknowledgement path must still record the breach.
2. Have both detection paths use the same demo key, such as `INC-002:ack:1`. Create an escalation row with that key before sending a test alert. Treat an existing key as a replay. If a create times out, look up the exact key before deciding what happened.
3. Record the test delivery result separately as `Sent`, `Failed` or `Unknown`. For an uncertain delivery, verify the destination before attempting another send. Test retries and concurrent scans in the tenant before relying on the workflow.
4. Record the flow run, incident ID and escalation count. Verify the on-time case has zero entries, the overdue case has one entry even after reruns, and supervisor approval closes the current repair revision.

[Scheduled triggers](https://learn.microsoft.com/en-us/power-automate/triggers-introduction) · [SharePoint connector](https://learn.microsoft.com/en-us/sharepoint/dev/business-apps/power-automate/sharepoint-connector-actions-triggers)

**Verification status** · The local tests cover request shape, seed validation and the incident rules. List creation, app screens, real permissions and flow delivery need a tenant rehearsal.
