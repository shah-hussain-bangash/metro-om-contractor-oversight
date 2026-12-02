# End-to-end production plan

**Current status** · The local incident workflow, reporting and extraction checks are available. Production engineering includes [release readiness](../04-production-engineering/release-readiness/README.md), [recovery](../04-production-engineering/recovery-rehearsal/README.md) and [monitoring drills](../04-production-engineering/monitoring/README.md). Microsoft tenant validation and production rollout are planned. [Build order](../README.md#build-order)

## 1. Product scope and ownership

Give metro operations teams one place to report maintenance incidents, assign contractors, track service-level agreements (SLAs), check repair evidence and report contractor performance. Start with one station, one escalator and one contractor using fictional data. Expand through an approved pilot before enabling additional stations or suppliers.

| Role | Responsibility |
| --- | --- |
| Station reporter | Record the asset, fault, severity and observation time. |
| Operations dispatcher | Confirm scope and severity, assign the incident, and handle reassignment. |
| Contractor technician or lead | Acknowledge assigned work, submit repair updates and attach evidence. |
| Maintenance supervisor | Verify or reject repair evidence, approve closure and review reopenings. |
| PMO or contract manager | Review workload, response times, overdue work and recurring asset faults. |
| Platform owner and support | Manage releases, licensing, access, monitoring and recovery. |

The operations sponsor owns scope. The contract owner signs off on SLA rules and calendars. The data owner defines retention and report access. The release owner approves production cutover. Railway incident and emergency procedures remain governed by the operator's approved systems and processes.

## 2. Solution architecture

| Layer | First demo | Production decision and evidence |
| --- | --- | --- |
| User experience | Internal Power Apps canvas app with report, assignment, repair and supervisor screens. | Use a staff app and choose an approved external access model. Evaluate Entra guest access for a controlled contractor group or authenticated Power Pages when a dedicated contractor portal is needed. Validate licensing and access with real test identities. |
| Operational records | SharePoint List and fictional records in a demo site. | Prefer Dataverse when record ownership, relationships, audit and multiple contractors require it. Choose the system of record with the platform and data owners. Rehearse migration from the demo list if the store changes. |
| Automation | Power Automate for assignment, acknowledgement deadline, repair review and notification. | Configure separate connections per environment, business calendars, repeat-safe reminders, bounded retries, failure monitoring and reconciliation. |
| Evidence and reporting | Repair notes and sample attachments. Power Query and Power BI summarize operational records. | Protect attachments with the same scope as the incident. Publish a governed semantic model, verify data refresh and report access, and reconcile totals with the source. |
| Applied AI | Add after the incident workflow works. | Evaluate AI Builder or another approved document extraction service on labeled repair reports. Validate fields against records and send uncertain or conflicting outputs to review. Approvals and closure require a human decision. |

App access and data permissions are separate configuration steps. Test what a contractor can access through the app, direct record links, attachments and reports. Power Pages requires table permissions associated with web roles. [Canvas app sharing](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/share-app) · [Guest access](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/share-app-guests) · [Power Pages table permissions](https://learn.microsoft.com/en-us/power-pages/security/table-permissions)

## 3. Data and workflow rules

| Record | Required information |
| --- | --- |
| Asset | Asset ID, station, owner, asset type and active status. |
| Contractor and contract | Contractor ID, responsible contacts, asset or station scope, service hours and SLA policy version. |
| Incident | Stable ID, asset, severity, status, reporter, reported time, assignee, acknowledgement due time, acknowledgement time and repair time. |
| Repair evidence and decision | Incident ID, evidence version, controlled attachment reference, work completed, reviewer, decision, reason and timestamp. |
| Audit and notifications | Incident ID, actor, time, prior and resulting state, event ID, destination category and delivery outcome. |

**Main lifecycle** · Reported → Assigned → Acknowledged → Repair submitted → Supervisor review → Closed. Rejected evidence returns to the contractor. Support explicit reassignment, cancellation and reopening with a reason and an audit entry.

**SLA calculation** · Define when the clock starts, the contract's time zone and working calendar, whether exact-deadline acknowledgement is on time, and the effects of pauses, reassignments and reopened cases. Store UTC timestamps and the SLA policy version. The demo uses a two-hour acknowledgement deadline measured from assignment. An acknowledgement at or before the deadline is on time.

**Failure handling** · Recheck current status before escalating. Use a stable incident and SLA-cycle key to deduplicate automated actions and reconcile timeouts. Record the attempt and its outcome, including an uncertain delivery. Test repeated runs, simultaneous acknowledgement, provider failure and replay from a support queue. Repair approval must reference the current evidence version.

## 4. Security, governance and reporting

- Assign permission groups for staff, each contractor, supervisors, PMO viewers and support. Scope records at the data layer. Test that one contractor cannot read or change another's work, download its attachments or see its report rows. Test user offboarding.
- Define data loss prevention policies for connectors and approve notification destinations. Review evidence retention, applicable privacy and residency requirements, access audits and the handling of sensitive uploads with the organization. Keep credentials and real contractor data out of GitHub.
- Publish KPI definitions with the date window, exclusions, denominator and refresh timestamp. Start with open incidents, overdue acknowledgements, median response time, on-time response rate, repeat faults and repair verification turnaround. Reconcile each measure against an independently checked source sample.
- Use report audiences and row-level security where required. Test with actual viewer identities and check export permissions. [Data policies](https://learn.microsoft.com/en-us/power-platform/admin/wp-data-loss-prevention) · [Power BI row-level security](https://learn.microsoft.com/fabric/security/service-admin-row-level-security)

## 5. Build sequence and definition of done

| Phase | Deliverable | Evidence required to finish |
| --- | --- | --- |
| 1. Foundations | Agreed current workflow, proposed workflow, roles, contract rules, synthetic dataset and data dictionary. | Sponsor review and traceable acceptance cases. |
| 2. Working demo | Power Apps form, SharePoint list, assignment, acknowledgement, one overdue escalation, and supervisor closure. | Recorded walkthrough and tests for on-time, late, duplicate and rejected evidence paths. |
| 3. Reporting and AI evaluation | Power Query transformations, Power BI dashboard, and an evaluated extraction demo if AI is included in scope. | KPI reconciliation, role-based report checks and field-level AI results with examples of extraction failures. |
| 4. Production engineering | Approved data store and contractor access, separate development/test/production environments, solution-based releases, documented data provisioning, telemetry, recovery and security review. | Versioned release, access matrix, security tests, performance and failure tests, and a timed backup and restore rehearsal. |
| 5. Pilot | [Controlled pilot plan](../05-controlled-pilot/README.md) for one station, one asset and one contractor, with training and support. | Signed user acceptance, completed migration comparison, agreed service measures and a tested rollback. |
| 6. Production launch and handover | [Cutover and operational handover runbook](../06-launch-and-handover/README.md) covering rollout, support queue, monitoring alerts, escalation contacts and scheduled reviews. | Sponsor and release-owner approval, release verification, baseline and pilot metrics, and documented ownership. |

Use Power Platform solutions for app and automation components where supported. Bind the target environment's connection references and variables during deployment. Version the solution and validate dependencies before promoting it. Provision SharePoint lists and approve their permissions separately when they are part of the design. Record how to redeploy the previous release and what to do with records written after cutover. [Power Platform application lifecycle management](https://learn.microsoft.com/en-us/power-platform/alm/overview-alm)

## 6. Production acceptance checklist

- [ ] Platform team confirms tenant, environments, licenses, external access and connector policies.
- [ ] Incident states, severity rules, SLA boundaries, data refresh and KPI formulas pass user acceptance.
- [ ] Unauthorized cross-contractor reads, writes and exports are denied in the app and at the data source.
- [ ] Retries, approval timeouts, stale evidence, bad uploads, failed notifications and duplicate requests have tested outcomes.
- [ ] Agreed peak load, dashboard freshness, notification delay and accessibility are validated.
- [ ] Business owners set measurable availability, recovery time and acceptable data loss targets. The team proves recovery against them in a rehearsal.
- [ ] Migration reconciles asset, incident and attachment counts, owners and open SLA timers. The team verifies the rollback route and its records.
- [ ] Runbooks explain how to handle delayed automations, failed report refreshes, account offboarding, support escalation and release recovery.
- [ ] Operator, contractor lead, security, data and release owners record acceptance before real launch.

**Build first** · Create the synthetic incident dataset, the SharePoint fields and the acceptance cases for the broken escalator. Then build the reporting form and prove the deadline and closure paths before adding a dashboard or AI.
