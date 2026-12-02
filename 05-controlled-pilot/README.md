# 05 · Controlled pilot

Rehearse incident reporting, contractor acknowledgement, repair approval and reporting with one station, one escalator and one contractor. The synthetic scope is **Station A**, **ESC-01** and **demo-maintenance**. A live pilot uses the same narrow scope after the operator confirms the site, asset, contractor, time window and fallback procedure.

## 1. Prepare and train

| Step | Owner | Evidence |
| --- | --- | --- |
| Confirm pilot scope and service measures | Operations sponsor and contract owner | Named station, asset, contractor, shifts, pilot window, SLA rule and approved limits |
| Verify the release and audience | Platform and access reviewers | [Release record and access observations](../04-production-engineering/release-readiness/README.md) for the exact candidate and bindings |
| Walk through the incident workflow | Station reporter, dispatcher, contractor and supervisor | Each role completes its own scenario using a separate test identity |
| Brief support and reporting owners | Operations lead | Support coverage, fallback contact route, [monitoring checks](../04-production-engineering/monitoring/README.md) and a Power BI reconciliation example |

During rehearsal, use synthetic records and sandbox notifications. For a live pilot, keep the operator's emergency and incident procedures in effect. Capture results and permissions in the approved internal location.

## 2. Run acceptance and reconcile the migration

1. Run all [12 user acceptance cases](uat-cases.csv). Record each case outcome and the linked evidence for this scope, release and rehearsal. Keep the authorized [access review](../04-production-engineering/release-readiness/access-cases.csv) as supporting evidence.
2. Take source and target inventories for the same checkpoint and pilot scope. Use stable incident, revision, attachment and escalation identifiers. Agree the field mapping and canonical serialization before fingerprinting records. Include operational fields such as station, contractor, deadlines and decision state. Compare attachment content with SHA-256, and review version and permission data separately.
3. Resolve every missing, extra or changed record. Rehearse the journal and fallback switch against the same candidate using the [recovery runbook](../04-production-engineering/recovery-rehearsal/README.md).
4. Record approved limits for acknowledgement SLA, alert confirmation, report freshness and recovery. At each pilot check-in compare the observed values with the agreed limits and preserve their measurement windows and denominators. The [monitoring demo limits](../04-production-engineering/monitoring/README.md) are examples for rehearsal.

## 3. Make the go/no-go decision

Run from the repository root with Python 3.11 or later

```sh
python 05-controlled-pilot/check_pilot.py 05-controlled-pilot/demo-pilot-evidence.json
python -m unittest discover -s 05-controlled-pilot -v
```

The [synthetic evidence record](demo-pilot-evidence.json) demonstrates the input format. The checker compares 12 UAT outcomes, five readiness gates and four migration inventories. A documented failure, missing result or migration difference returns `no_go` with exit code 1. A complete synthetic record returns `rehearsal_passed`. A complete tenant record returns `ready_for_owner_review`. Malformed input exits with code 2.

The checker evaluates the evidence record. The operations sponsor and release owner must verify the referenced evidence against the actual release, record written acceptance and select the start window. Keep the approval and tenant evidence in the approved operational record.

## 4. Operate and close the pilot

- **Start** · Enable intake for the selected group only, keep the agreed fallback available, and verify one incident and the first report refresh.
- **Check each pilot shift** · Reconcile new incident IDs and unresolved alerts, review service measures and confirm support coverage. Record exceptions and assign an owner.
- **Pause and fall back** · If access crosses the approved boundary, a critical incident or evidence record goes missing, or a critical notification cannot be verified, pause affected intake and alert delivery. Switch back to the incumbent process, preserving pending writes and delivery evidence for reconciliation.
- **Close** · Compare pilot results with the baseline, reconcile all open work, and decide whether to extend the pilot, correct issues and repeat, or proceed to launch review. Pilot completion and wider rollout have separate approval records.

The synthetic rehearsal verifies the decision logic and fixture format. Live user acceptance, migration, training and authorization are pending.
