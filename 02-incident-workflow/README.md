# 02 · Incident workflow

The Python reference runs the two fictional cases from the phase 01 CSV and prints a JSON timeline. It models roles and assignments in memory. Run it with Python 3.11 or later.

```sh
cd 02-incident-workflow
python run_demo.py
python -m unittest discover -s tests -v
```

Expected results

| Case | Final status | Escalations |
| --- | --- | --- |
| INC-001 | Closed after supervisor approval | 0 |
| INC-002 | Closed after supervisor approval | 1 |

## Microsoft implementation sequence

1. Use the [SharePoint setup and Power Platform build](sharepoint/README.md) to prepare the incident and escalation lists.
2. Build the [Power Apps incident form](power-apps/README.md) using the demo list. Then add separate actions for dispatcher assignment, contractor acknowledgement, repair submission and supervisor review.
3. In Power Automate, record assignment and calculate the two-hour deadline. Add a scheduled cloud flow to check assigned incidents past their deadline. Re-read the current record immediately before writing an overdue event.
4. Use an incident key to track the demo overdue event and record delivery status separately. Test frequent and repeated scans. Verify that each case generates the expected number of alerts. The local reference exercises serial calls. Configure and test concurrency, retries and uncertain delivery before accepting the tenant implementation.
5. Run the [acceptance cases](../01-foundations/README.md#acceptance-cases) with test identities and capture the app screens and flow history. Verify list permissions separately from form visibility.

The app and flows require a Microsoft development environment and tenant validation. [Microsoft Learn on scheduled flows](https://learn.microsoft.com/en-us/power-automate/triggers-introduction) · [SharePoint connector actions](https://learn.microsoft.com/en-us/sharepoint/dev/business-apps/power-automate/sharepoint-connector-actions-triggers)
