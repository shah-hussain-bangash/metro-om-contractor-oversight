# 04A · Access and release readiness

Verify who can use the incident app, flows, evidence files and reports. Check that the tested and approved solution package is the same one selected for production and that target settings point to the intended resources.

## 1. Separate the environments

| Environment | Data and notifications | Solution package |
| --- | --- | --- |
| Development | Synthetic records, test identities and sandbox destinations | Edit the unmanaged solution and track its source. |
| Test | Synthetic rehearsals, test identities and sandbox destinations | Import the managed release candidate and run acceptance tests. |
| Production | Restricted operational records, authorized identities and approved destinations | Promote the same managed release candidate with production bindings. |

Use distinct environments, operational and evidence stores, report workspaces, and workflow connection bindings. The [synthetic manifest](demo-release.json) shows the inventory. Review resolved connection targets and environment variables before promotion. Keep tenant-specific evidence, live destinations and secrets in the authorized release system. Provision and validate the backing data stores and reporting workspace independently of the solution package. [Power Platform ALM](https://learn.microsoft.com/en-us/power-platform/alm/basics-alm) · [Deployment pipelines](https://learn.microsoft.com/en-us/power-platform/alm/pipelines)

## 2. Rehearse access with separate identities

Run the [20 access cases](access-cases.csv) in test. Use two stations and two contractors with distinct assignments. Run both allowed and denied cases. Use the actual entry point listed for each case, including direct data or file access where indicated. For a denial, confirm the identity was authenticated, the request was denied for the intended scope and no state changed. Capture a test run reference for each observation.

- Keep contractor access scoped to assigned incidents and evidence. Enforce workflow authorization on the authenticated caller before a privileged connection reads or updates a record. Validate direct access and offboarding.
- Verify supervisor approval against the current revision and assigned review. Use the [repair review flow](../../02-incident-workflow/repair-review/README.md) for that test.
- Keep the Phase 04A report audience internal. Test scoped report consumers as Viewers, and verify their export permissions separately. Apply the same access requirements to published detail views. [Power BI row-level security](https://learn.microsoft.com/fabric/security/service-admin-row-level-security)

Record results using the columns in [sample observations](demo-observations.csv). Those rows are fabricated inputs for the offline rehearsal.

## 3. Verify the release record

Run from this directory with Python 3.11 or later

```sh
python verify_release.py --manifest demo-release.json --artifact demo-artifact.txt --observations demo-observations.csv
python -m unittest -v
```

The clean rehearsal returns `checks_passed`. The verifier blocks mismatched or missing access evidence, shared bindings, unsafe test notification settings, and an artifact whose SHA-256 differs from the tested or approved package. It also checks the checksum of the access observations. A failed check exits with code 1. Invalid inputs exit with code 2.

For a tenant release, record the candidate package and access results at the end of the test run. Have the release reviewer verify the evidence references and compare the target inventory with the resolved connections and settings. Record the approval against the exact package hash. Run the verifier against those recorded inputs immediately before promotion, then capture the deployed version and confirm data access, alert destination and report refresh with designated test identities. Preserve the approved package and release record for the recovery rehearsal.

The verifier checks local files and recorded claims. Evidence authenticity, effective permissions, managed package contents and tenant deployment need separate verification. The sample artifact is an inert text file.
