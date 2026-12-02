"""Evaluate a synthetic 30-minute early warning for acknowledgement SLA breaches."""

import json
import math
import random
from collections import Counter
from dataclasses import dataclass


SLA_MINUTES = 120
CHECKPOINT_MINUTES = 30
THRESHOLD = 0.40
SIGNALS = ("high_queue", "off_shift", "repeat_fault")


@dataclass(frozen=True)
class Signals:
    high_queue: bool
    off_shift: bool
    repeat_fault: bool


@dataclass(frozen=True)
class Case:
    day: int
    signals: Signals
    acknowledgement_minutes: int

    @property
    def breached(self):
        return self.acknowledgement_minutes > SLA_MINUTES


def synthetic_history():
    generator = random.Random(7301)
    rows = []
    for day in range(1, 81):
        for _ in range(15):
            high_queue = generator.random() < 0.50
            off_shift = generator.random() < 0.35
            repeat_fault = generator.random() < 0.30
            signals = Signals(high_queue, off_shift, repeat_fault)
            minutes = round(generator.gauss(68 + 31 * high_queue + 27 * off_shift + 18 * repeat_fault, 28))
            rows.append(Case(day, signals, max(1, minutes)))
    return rows


def split_at_checkpoint(cases, first_test_day):
    # Score only the population that is still waiting at the decision time.
    eligible = [case for case in cases if case.acknowledgement_minutes > CHECKPOINT_MINUTES]
    return ([case for case in eligible if case.day < first_test_day],
            [case for case in eligible if case.day >= first_test_day])


class RiskModel:
    def __init__(self, cases, fields=SIGNALS):
        if not cases:
            raise ValueError("Training cases are required.")
        self.fields = fields
        self.class_counts = Counter(case.breached for case in cases)
        self.signal_counts = Counter((case.breached, name, getattr(case.signals, name))
                                     for case in cases for name in fields)

    def score(self, signals):
        def log_likelihood(outcome):
            total = self.class_counts[outcome]
            prior = (total + 1) / (self.class_counts.total() + 2)
            return math.log(prior) + sum(
                math.log((self.signal_counts[outcome, name, getattr(signals, name)] + 1) / (total + 2))
                for name in self.fields
            )

        return 1 / (1 + math.exp(log_likelihood(False) - log_likelihood(True)))


def metrics(predictions):
    counts = Counter((score >= THRESHOLD, outcome) for score, outcome in predictions)
    tp, fp, fn, tn = (counts[key] for key in ((True, True), (True, False), (False, True), (False, False)))
    return {
        "alerts": tp + fp, "true_positives": tp, "false_positives": fp,
        "false_negatives": fn, "true_negatives": tn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "brier_score": round(sum((score - outcome) ** 2 for score, outcome in predictions) / len(predictions), 4),
    }


def evaluate():
    cutoff = 61
    training, test = split_at_checkpoint(synthetic_history(), cutoff)
    model = RiskModel(training)
    baseline = RiskModel(training, ("high_queue",))
    return {
        "mode": "synthetic_offline",
        "checkpoint_minutes": CHECKPOINT_MINUTES,
        "sla_minutes": SLA_MINUTES,
        "first_test_day": cutoff,
        "training_cases_pending_at_checkpoint": len(training),
        "test_cases_pending_at_checkpoint": len(test),
        "test_breaches": sum(case.breached for case in test),
        "alert_threshold": THRESHOLD,
        "queue_only_baseline": metrics([(baseline.score(case.signals), case.breached) for case in test]),
        "three_signal_model": metrics([(model.score(case.signals), case.breached) for case in test]),
        "example_risk_score": round(model.score(Signals(True, True, False)), 4),
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
