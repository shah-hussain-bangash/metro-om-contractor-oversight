# 03B · Repair report extraction and evaluation

Draft four fields from a contractor repair report for the supervisor reviewing an existing evidence revision. The extraction path surfaces missing fields, low confidence, conflicts with incident records and stale revisions. Closure stays with the [Phase 02D supervisor decision workflow](../../02-incident-workflow/repair-review/README.md).

## 1. Run the local evaluation

From the repository root with Python 3.11 or later

```sh
python 03-reporting-and-ai/repair-report-extraction/evaluate.py
python -m unittest discover -s 03-reporting-and-ai/repair-report-extraction -v
```

The [synthetic fixtures](fixtures.json) contain the document text, trusted incident context, manually labeled fields and the expected route. The local extractor reads only the document text. The evaluator compares its output with the labels after routing. The [saved results](baseline-results.json) can be regenerated with the first command.

| Local baseline result | Count |
| --- | ---: |
| Documents matching all four field labels, including expected blanks | 8 of 9 |
| Routes matching the expected route | 8 of 9 |
| Incorrect drafts flagged ready for supervisor review | 0 of 9 |
| Correct work summaries recovered | 7 of 8 labeled |

The missed case uses “Technician note” in place of “Work summary.” The baseline abstains and sends the case for correction. The wrong-asset case is extracted accurately and still requires correction because the extracted value conflicts with the incident record. These results describe a rule-based baseline on nine synthetic text cases. An AI Builder model run and OCR evaluation are pending.

## 2. Apply the review rules

| Check | Decision |
| --- | --- |
| Incident ID and asset ID | Compare with the trusted record retrieved for the existing evidence item. |
| Completion timestamp | Require an explicit timezone and a value between acknowledgement and receipt, inclusive, for this demo. |
| Work summary | Require a nonempty value and ask the supervisor to verify it against the source. |
| Confidence | For model predictions, require a numeric score from 0 to 1 on each populated field. Scores below 0.80 route to correction. This is a demo threshold to calibrate on held-out samples. |
| Incident state and revision | Require the current incident to be in supervisor review at the same revision as the extraction job. |

`ready_for_supervisor` means the supervisor receives a draft to verify against the report. `manual_correction` gives the supervisor the issues to resolve. A stale job goes to the review queue for reconciliation. It can only be rerun against the current authoritative evidence. High confidence can accompany an invented summary, which is covered by the evaluator's tests.

## 3. Evaluate captured model predictions

In a development tenant, use synthetic training documents independently of the evaluation fixtures. Render each fixture's `document` text to a supported file format for the model and keep its `id` as the evaluation key. Pass only the fixture document to the model. Capture the corresponding field values and confidence scores from Power Automate. [Microsoft Learn on AI Builder document processing in a flow](https://learn.microsoft.com/ai-builder/form-processing-model-in-flow)

Write a JSON object keyed by **all** fixture IDs, with these field keys and value objects for each case. Set the `value` property to null or omit the field when the model abstains. Record the model version with the evaluation run.

```json
{
  "clean": {
    "incident_id": {"value": "INC-002", "confidence": 0.97},
    "asset_id": {"value": "ESC-01", "confidence": 0.96},
    "completed_at_utc": {"value": "2027-01-11T07:33:00Z", "confidence": 0.91},
    "work_summary": {"value": "Synthetic functional test completed.", "confidence": 0.94}
  }
}
```

```sh
python 03-reporting-and-ai/repair-report-extraction/evaluate.py --predictions predictions.json
```

Field precision is exact matches divided by populated predictions. Field recall is exact matches divided by populated labels. Timestamp matches use the equivalent UTC instant. An absent denominator yields null. The evaluator exits with code 1 if a draft with any incorrect field, or a case expected to require correction, is flagged ready. Review correction volume alongside field accuracy before tuning the threshold. Use an independent, broader evaluation set before enabling a tenant pilot.

## 4. Connect to the incident workflow

1. Start from an authorized evidence item. Record the incident ID, repair revision, immutable source version and model version with the draft so retries can identify the same job.
2. Load the authoritative incident and check the state and revision again immediately before routing. Surface ambiguous values and invalid or missing confidence to the reviewing supervisor.
3. Limit draft and source access to authorized reviewers. Store issue codes and job references in flow logs. Present the source alongside the draft during review.
4. Keep extraction drafts separate from the submitted evidence. Continue to use Phase 02D for the recorded decision and for revision-bound closure. Verify in the tenant that a duplicate or stale extraction cannot overwrite evidence or approve a repair.
