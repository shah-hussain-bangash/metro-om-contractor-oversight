# 03C · Early warning for acknowledgement SLA risk

Estimate the risk of missing the two-hour acknowledgement deadline when a contractor still has an unacknowledged incident 30 minutes after assignment. This gives a dispatcher 90 minutes to investigate. The regular overdue escalation remains a separate workflow.

## Run the evaluation

From the repository root with Python 3.11 or later:

```sh
python 03-reporting-and-ai/sla-risk/evaluate_risk.py
python -m unittest discover -s 03-reporting-and-ai/sla-risk -v
```

The seeded dataset contains 80 days of fictional assignments. Training uses days 1 to 60 and evaluation uses days 61 to 80. Only cases still pending at the 30-minute checkpoint are eligible. The model uses three signals available by then: a high open queue, an off-shift assignment and a repeat asset fault. Historical acknowledgement time supplies the label for evaluation and is excluded from the features. Acknowledgement at minute 120 is on time.

The standard-library implementation uses smoothed naïve Bayes. The baseline uses only the queue signal. Both use a demo alert threshold of 0.40. See the [saved results](demo-results.json).

| Metric on 292 held-out cases | Queue-only baseline | Three-signal model |
| --- | ---: | ---: |
| Alerts | 155 | 80 |
| Correct breach alerts | 70 | 49 |
| False alarms | 85 | 31 |
| Missed breaches | 20 | 41 |
| Precision | 45.2% | 61.3% |
| Recall | 77.8% | 54.4% |
| Brier score (lower is better) | 0.1911 | 0.1702 |

At the chosen threshold, the three-signal model produces fewer false alarms and misses more actual breaches. The simulated delay generator explicitly uses all three inputs, so the result tests the evaluation method on fictional data. Live predictive performance is unverified.

## Connect a future pilot

Capture the three features as they existed at the checkpoint, then join labelled outcomes after the deadline. Validate outcome completeness, score on a later time period and review alert volumes and misses with dispatchers before choosing a threshold. Route the score to an internal review queue with the incident ID and checkpoint time. During evaluation, the dispatcher reviews the risk without changing the contractual clock or triggering contractor alerts automatically.
