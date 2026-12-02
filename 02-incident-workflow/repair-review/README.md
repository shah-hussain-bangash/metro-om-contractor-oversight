# 02D · Repair evidence and supervisor approval

The assigned contractor submits evidence for each repair attempt. An independent supervisor reviews that revision and either approves closure or returns the incident to the contractor. Earlier evidence and decisions stay available when the contractor resubmits.

## 1. Build the two screens

| Screen | Display | Action |
| --- | --- | --- |
| Contractor repair | Incident ID, asset, current state and most recent return reason | Enter repair notes and an optional evidence reference. Submit from `Acknowledged`. |
| Supervisor review | Incident ID, asset, revision, notes, evidence reference and submitter | Open the specific revision. Approve or enter a reason and return it. |

Resolve the caller from the authenticated request. Verify the contractor assignment or supervisor authorization in the workflow before reading or writing protected records. Keep supervisor decision fields writable only by the workflow connection. For the demo, use references such as `INC-002-EVIDENCE-2`. Tenant file evidence needs restricted access and a reference pinned to the reviewed version.

## 2. Build the contractor submission flow

1. Read the incident with its current item version. Verify the authenticated contractor, `Acknowledged` state, expected revision and nonempty notes. Treat an unset incident revision as zero.
2. Create the next revision in [Metro Repair Evidence Demo](../sharepoint/lists.json). Set `Title` and `EvidenceKey` to a stable key such as `INC-002:repair:2`. Record the incident ID, repair revision, submitter, UTC submission time, notes, optional reference and `ReviewStatus = Pending`.
3. Use the incident's ETag to set `RepairRevision`, `RepairNotes` and `Status = Supervisor review` together. Queue review only when the incident points to that exact revision. On a duplicate key or uncertain write, look up the key and compare the submitter and submitted payload. Resume an identical request or surface a conflict if the payload differs.

## 3. Build the supervisor decision flow

1. Route review to the authorized supervisor using the incident ID and repair revision. Include the revision and a permission-scoped link in the request. If using Power Automate Approvals, treat the authenticated approval response as the decision input. [Create and test an approval workflow](https://learn.microsoft.com/en-us/power-automate/modern-approvals)
2. After the response, re-read the incident and the exact evidence row. Verify supervisor authorization and independence from the submitter. For a new decision, require `Supervisor review`, the matching current revision and a pending evidence row. Require a reason when returning the repair. Route an already recorded decision to the replay check in step 4.
3. Write the decision to the evidence row with its ETag. Set `ReviewStatus`, `ReviewedBy`, `ReviewedAtUtc` and `ReviewReason`. Apply that stored decision to the incident with its own ETag. Approval sets `Closed` and `ClosedAtUtc` from the review timestamp. A return sets `Acknowledged`; the next submission creates a new revision.
4. On a precondition failure or replay, re-read both records. If the stored decision matches the reviewer, outcome and reason, apply it only when the incident is still in `Supervisor review` at that revision. An already applied decision or a later revision needs no update. Flag different decisions or incompatible states for investigation. [SharePoint REST conditional updates](https://learn.microsoft.com/en-us/sharepoint/dev/sp-add-ins/working-with-lists-and-list-items-with-rest)

If a submission stops after creating the evidence row, a controlled retry can link that row while the incident is still acknowledged at the preceding revision and assigned to the same contractor. Keep the row available for investigation if those conditions change. Record the flow run and evidence key so the support team can trace a partial update.

## 4. Verify the workflow

Run the [local demo and tests](../README.md). In the fictional overdue case, the supervisor returns revision 1 for a missing test result, then approves revision 2. The output shows both decisions and their evidence references.

| Case | Expected outcome |
| --- | --- |
| Assigned contractor submits evidence | One revision becomes available for review. |
| Wrong contractor submits or contractor attempts self-approval | Access is denied and the incident state and history stay intact. |
| Supervisor returns revision 1 and contractor resubmits | Revision 1 keeps its original evidence and return reason. Revision 2 enters review. |
| A stale revision 1 approval arrives during revision 2 review | Revision 2 remains pending. |
| Supervisor approves revision 2 and the decision is replayed | The incident closes once and records the original approval time. |
| The evidence decision saves and the incident update fails | A tenant replay completes the matching update or flags a conflict for investigation. |

The Python reference validates the incident rules in memory. Power Apps screens, approval delivery, SharePoint permissions and conditional writes require the tenant rehearsal.
