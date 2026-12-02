import json
import unittest
from pathlib import Path

from evaluate_risk import Case, RiskModel, Signals, evaluate, split_at_checkpoint, synthetic_history


class RiskTests(unittest.TestCase):
    def test_exact_checkpoint_excluded_and_exact_deadline_on_time(self):
        signals = Signals(False, False, False)
        cases = [Case(1, signals, 30), Case(1, signals, 31),
                 Case(2, signals, 120), Case(2, signals, 121)]
        train, test = split_at_checkpoint(cases, 2)
        self.assertEqual(train, cases[1:2])
        self.assertEqual([case.breached for case in test], [False, True])

    def test_holdout_outcomes_do_not_change_the_model(self):
        train, test = split_at_checkpoint(synthetic_history(), 61)
        self.assertLess(max(case.day for case in train), min(case.day for case in test))
        model = RiskModel(train)
        signals = test[0].signals
        original = model.score(signals)
        changed = Case(test[0].day, signals, 900)
        self.assertEqual(original, model.score(changed.signals))
        self.assertGreater(original, 0)
        self.assertLess(original, 1)

    def test_reproduces_and_reconciles_saved_results(self):
        saved = json.loads(Path(__file__).with_name("demo-results.json").read_text(encoding="utf-8"))
        self.assertEqual(evaluate(), saved)
        for name in ("queue_only_baseline", "three_signal_model"):
            result = saved[name]
            self.assertEqual(result["true_positives"] + result["false_negatives"], saved["test_breaches"])
            self.assertEqual(result["true_positives"] + result["false_positives"], result["alerts"])


if __name__ == "__main__":
    unittest.main()
