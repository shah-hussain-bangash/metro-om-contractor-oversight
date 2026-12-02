# 04B · Backup, restore and rollback rehearsal

Restore Metro operational records into an isolated store, reconcile the snapshot, replay a write received after the backup and verify that retrying the replay creates zero duplicates.

## 1. Run the timed drill

From the repository root with Python 3.11 or later

```sh
python 04-production-engineering/recovery-rehearsal/rehearse.py
python -m unittest discover -s 04-production-engineering/recovery-rehearsal -v
```

The drill uses the [Phase 02 demo incidents](../../02-incident-workflow/README.md), adds one open acknowledgement deadline, and writes to disposable SQLite databases. The restores require a matching backup checksum and a fresh target. The command compares every restored row and attachment byte with the expected snapshot, checks referential integrity, then replays the journal and compares again.

| Evidence | At restore | After replay |
| --- | ---: | ---: |
| Incidents | 3 | 4 |
| Repair revisions and decisions | 3 | 3 |
| Synthetic evidence attachments | 3 | 3 |
| Escalation records | 1 | 1 |

The simulated snapshot is five minutes old. The journal recovers the one known post-backup incident. Replaying it again adds zero rows. A conflicting incident with the same ID stops replay. The drill records elapsed time for the local backup and for restore, replay and reconciliation. These measurements cover the tiny SQLite fixture. Tenant recovery time and the acceptable data-loss window still need business approval and a separate measurement.

## 2. Choose the recovery path

| Incident | First recovery action |
| --- | --- |
| A release is faulty and its data is intact | Pause affected flows and decide whether new writes can be accepted safely. Check schema compatibility and the effect on changes made since deployment. Rehearse redeploying the approved prior release in test, then use the [04A release record](../release-readiness/README.md) to verify the artifact and target bindings. [Redeploy past Power Platform solution versions](https://learn.microsoft.com/power-platform/alm/redeploy-past-solution-versions) |
| An operational record, file or store is damaged | Preserve the current state and identify the last known good recovery point. Restore into an isolated target with notifications disabled. Use the selected store's approved recovery mechanism. [Power Platform environment backup and restore](https://learn.microsoft.com/power-platform/admin/backup-restore-environments) · [SharePoint recycle bin recovery](https://support.microsoft.com/en-us/sharepoint/admin/restore-items-in-the-recycle-bin-that-were-deleted-from-sharepoint-or-teams) |

The tenant backup inventory should cover the solution package and binding record, the incident and escalation stores, evidence versions and file permissions, and the reporting model and refresh settings. Record each component's recovery point. In a SharePoint-backed deployment, verify list and file recovery independently from the Power Platform solution. Keep the post-checkpoint journal and delivery evidence available independently of the failed store.

## 3. Reconcile before resuming traffic

1. **Contain and time the incident.** Record interruption time, last known good point and recovery owner. Pause write paths and affected notifications with the operator's approval. Export post-checkpoint writes and unresolved deliveries before any rollback.
2. **Restore to isolation.** Restore the selected components using approved backup copies. Record backup identifiers, timestamps, target bindings and restore duration.
3. **Reconcile records and changes.** Compare incident counts and stable IDs, assigned contractors, open SLA deadlines, repair revisions and decisions, attachment versions and permissions, and the escalation ledger. Replay confirmed writes by stable key. Hold conflicts and uncertain deliveries for review, and preserve sent keys so the alert flow cannot blindly resend them.
4. **Verify and reopen.** Recheck one on-time acknowledgement, one overdue case, one supervisor decision and a Power BI refresh. Verify a denied cross-contractor access case and record the time the operator confirms service is usable. Record specific lost or unreconciled writes and compare the measured result against the approved targets before closing the incident.

The local drill exercises data recovery and replay. Live application rollback, Power BI refresh, effective permissions and notification recovery need the Microsoft tenant and approved test identities.
