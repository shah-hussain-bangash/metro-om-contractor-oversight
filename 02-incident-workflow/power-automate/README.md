# 02C · Assignment, acknowledgement and overdue alerts

This build guide follows the [SharePoint setup](../sharepoint/README.md) and [Power Apps incident form](../power-apps/README.md). It uses one response cycle per fictional incident and a two-hour deadline measured from assignment. The [flow contract](flow-contract.json) maps the fields used by each action. It is a build reference for the flow designer.

## 1. Dispatcher assigns the incident

1. Accept an incident reference and the selected contractor from the dispatcher screen. Verify the caller is an authorized dispatcher and read the current incident.
2. Continue only from `Reported`. Capture the assignment time once on the flow side. Set `Status` to `Assigned` and write the contractor, assignment time and acknowledgement deadline together.
3. Use a conditional update against the record version. If it changes before the update, reload it and re-evaluate whether assignment is still allowed.

Name a **Compose** action `AssignedAtUtc` and set it to `utcNow()`. For the demo deadline use this expression.

```text
addHours(outputs('AssignedAtUtc'), 2)
```

## 2. Contractor acknowledges the assignment

1. Read the incident and verify the authenticated caller belongs to its assigned contractor. Continue only from `Assigned`.
2. Capture the acknowledgement time once and conditionally write `AcknowledgedAtUtc` and `Acknowledged` status. Preserve the original deadline for reporting.
3. Compare the saved acknowledgement time with the deadline. If the acknowledgement was late, run the same event reservation logic as the scheduled scan. A late response still counts as a breach when it arrives before the scan.

For SharePoint REST updates, use the item version returned by the read in `If-Match`. A version conflict requires a fresh read and decision. Test this with two simultaneous updates in the development tenant. [SharePoint update and ETag reference](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/working-with-lists-and-list-items-with-rest)

## 3. Scheduled scan reserves one escalation

1. Add a scheduled flow. Find assigned rows past their acknowledgement deadline. Re-read each candidate and skip rows that are still on time or have no valid assignment or deadline.
2. Set a Compose action named `DetectionTimeUtc` to the observed time for the decision. Use the stored acknowledgement time for the late-acknowledgement path and the current scan time for the unacknowledged path. Set a `DueAtUtc` Compose output from the validated stored deadline. An acknowledgement exactly at the deadline is on time.

```text
greater(ticks(outputs('DetectionTimeUtc')), ticks(outputs('DueAtUtc')))
```

3. Build the event key from the validated incident reference. Both detection paths must use the same key. For the first demo cycle, `INC-002` becomes `INC-002:ack:1`.
4. Create an escalation record with the unique key and `Pending` delivery status. Only the run that confirms its new reservation should attempt a test notification. On an existing key, inspect the existing record. If creating the record times out, look up the key and send the outcome for review.
5. Update the delivery status to `Sent`, `Failed` or `Unknown`. Reconcile an unknown outcome against the approved test destination before retrying. A successfully reserved event and a confirmed notification are separate facts.

The two lists do not share a transaction. The first tenant rehearsal must check concurrent scans, a late acknowledgement during the scan, and a lost notification response. For a production rollout, confirm the retry and recovery design with the platform owner before enabling contractor notifications. [Scheduled cloud flows](https://learn.microsoft.com/en-us/power-automate/triggers-introduction) · [Power Automate expression reference](https://learn.microsoft.com/en-us/azure/logic-apps/expression-functions-reference)

## 4. Rehearse the rule offline

From `02-incident-workflow`, run:

```sh
python escalation_plan.py power-automate/overdue-demo.json --at 2027-01-11T07:01:00Z
python -m unittest discover -s tests -v
```

The planner prints the proposed record for `INC-002:ack:1`. If the same key is added to the fixture's existing events, the planner reports `already recorded`. The exercise uses synthetic UTC timestamps and does not call SharePoint or send messages.

| Case | Expected result |
| --- | --- |
| No acknowledgement at the exact demo deadline | No escalation yet. |
| Late acknowledgement before the scheduled scan | The acknowledgement path proposes the same escalation key as the scan. |
| Two runs try to reserve the same event | The unique SharePoint key must allow one record in the tenant. |
| Notification times out | Record an uncertain delivery, then reconcile it before retrying. |
| Wrong contractor tries to acknowledge | Reject the action based on the caller and current assignment. |

**Verification status** · The planner and local tests are verified. The flows, list permissions, concurrency and notification delivery still require a Microsoft development tenant.
