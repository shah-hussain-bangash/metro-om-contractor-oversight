# Metro O&M local browser validation

The synthetic Station A demo was exercised in Chrome on macOS on 2 December 2026 using the [local setup ZIP](../downloads/Metro-OM-Local-Setup.zip).

| Scenario | Observed result |
| --- | --- |
| Scan an overdue acknowledgement | The dashboard showed **1 incident escalated** and the Escalated total became **1**. |
| Repeat the scan | The dashboard showed **No new escalations** and the total stayed at **1**. |
| Close an escalated incident | The supervisor approved revision 1 of `INC-002`. The dashboard showed **Closed** and **Revision 1 · Approved**. |
| Acknowledge on time | `INC-001` was acknowledged at 07:01 UTC, before its 09:01 UTC deadline. |
| Return and resubmit a repair | The supervisor returned revision 1 of `INC-001` with feedback. The contractor submitted revision 2, which entered supervisor review. |
| Approve the current revision | The supervisor approved revision 2 of `INC-001`. The closed incident retained both the return and approval decisions. |

The final dashboard showed **0 open, 1 escalated, and 2 closed**. These were synthetic records in the local demo.

## Fresh local checkout walkthrough

The follow-up run used a fresh checkout on macOS. All 59 automated tests and 10 preflight checks passed before the browser walkthrough.

| Browser step | Observed result |
| --- | --- |
| Close the previously escalated incident | `INC-002` went from Assigned to Acknowledged, then Supervisor review and Closed. The incident showed **Revision 1 · Approved**. |
| Report a new fault | The incident form created `INC-003` for a synthetic intermittent stop on ESC-01. |
| Assign and acknowledge on time | The dispatcher assigned `INC-003` with a 09:01 UTC deadline. The contractor acknowledged it at the simulated time of 07:01 UTC. |
| Rescan | **No new escalations** appeared and the Escalated total stayed at **1**. |
| Approve the new repair | The supervisor approved `INC-003` revision 1. The dashboard showed **1 open, 1 escalated, and 2 closed**. |

## Reproduce the automated checks

From the project root with Python 3.11 or later:

```sh
python scripts/preflight.py
python -m unittest discover -s local-demo -v
```

The [HTTP test](../local-demo/test_app.py) covers the two scan messages, duplicate prevention, incident intake, repair return and resubmission, rejection of stale approval, and closure. The local preflight covers the other project suites. Live Microsoft tenant testing and production deployment are pending.
