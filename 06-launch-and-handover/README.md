# 06 · Production launch and operational handover

Promote an approved Metro release, verify the incident workflow after cutover, and transfer ownership to the team that will run it. The commands here rehearse the decision using synthetic evidence.

## 1. Before cutover

1. Have the operations sponsor accept the [controlled pilot outcome](../05-controlled-pilot/README.md) and agree the release scope and cutover window. Keep expansion within that approved scope.
2. Confirm the exact candidate hash and target bindings with the [release verifier](../04-production-engineering/release-readiness/README.md). Complete the [production acceptance checklist](../docs/PRODUCTION-PLAN.md#6-production-acceptance-checklist), record access test evidence and confirm the support roster.
3. Capture the [recovery point and journal](../04-production-engineering/recovery-rehearsal/README.md). Reconcile open incidents, acknowledgement deadlines, current repair versions, attachments and pending notifications. Record baseline and pilot KPI windows, exclusions and denominators.
4. Obtain operations sponsor and release owner approval for the exact package hash, scope and window. Record the verification deadline and announce the fallback contact route through the operator's approved channel.

## 2. Cut over and verify

| Stage | Runbook action |
| --- | --- |
| Freeze | Pause affected intake and alerts at the agreed checkpoint. Capture writes and delivery outcomes received since the last snapshot. |
| Promote | Deploy the approved candidate and recheck the resolved connections, stores and notification destinations. Record the actual start and release ID. |
| Smoke test | Use designated identities to verify incident entry, assignment, acknowledgement and authorized repair closure. Confirm one test notification against its escalation key and reconcile the report refresh and source watermark. Verify a denied access case. |
| Resume | Reconcile the data and delivery ledger, then reopen intake for the approved audience after verification. Keep enhanced support staffed until handover. |
| Hold or recover | Hold the launch if pre-cutover evidence is incomplete. After cutover, a failed or overdue critical check triggers rollback review. Preserve subsequent writes and delivery evidence, and use the previously rehearsed recovery decision and fallback route. |

Use the [14 cutover and handover controls](cutover-controls.csv) to capture the owner, outcome, UTC timestamp and evidence reference for each step. During rollback review, the operations lead and release owner decide whether to correct the fault within the window or restore the approved fallback. Reconcile pending writes before re-enabling intake.

## 3. Hand over to operations

| Owner | Ongoing responsibility |
| --- | --- |
| Operations lead | Own the incident queue, shift handoff, contractor coordination and escalation route. |
| Platform and flow owners | Monitor runs and notification delivery, maintain target bindings and own release and recovery. |
| Reporting owner | Monitor refresh and source freshness, reconcile KPI changes and review viewer access. |
| Support lead | Accept the queue, coverage, runbooks, open issues and known limitations. Maintain named primary and backup owners in the internal support directory. |
| Operations sponsor | Schedule the next service review and decide whether to expand, hold or narrow the rollout based on observed results. |

Store the release ID, deployment and approval references, support routing, recovery point, reporting links and unresolved items in the internal handover record. Hand over only after smoke checks and reconciliation. Review the first shift's open incidents and alert outcomes using the [monitoring runbook](../04-production-engineering/monitoring/README.md).

## 4. Run the synthetic decision check

From the repository root with Python 3.11 or later

```sh
python 06-launch-and-handover/verify_launch.py 06-launch-and-handover/demo-launch-record.json
python -m unittest discover -s 06-launch-and-handover -v
```

The [sample record](demo-launch-record.json) returns `synthetic_handover_rehearsed`. Missing approval or failed readiness returns `hold_cutover` before the start. Failed or overdue critical verification after the start returns `rollback_review_required`. Missing support acceptance keeps handover pending. Blocking or pending results exit with code 1, and malformed input exits with code 2.

The verifier evaluates recorded claims and timestamps. For tenant records a passing result routes the evidence to the release or support owner for review. Live deployment, pilot sign-off and operational acceptance require the Microsoft tenant and the operator's approval.
