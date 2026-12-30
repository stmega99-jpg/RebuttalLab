"""A-169: the n_eval comparison of a retirement uses the evaluated items of the retirement candidates taken together (`joint`), not only those of
one record (`whole`). A small module of the mutant run; the whole set of cases is in tests.test_audit12."""
import unittest

from refeval import evaluate

from . import repro_audit13 as r13


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


HELD = ("draft_only", ("numeric_competing_candidate",))


class A169JointItems(unittest.TestCase):
    def test_the_minimal_configuration_stays_held(self):
        for m in r13.MODES:
            self.assertEqual(result(r13.build169(m)), HELD, m)
            self.assertEqual(result(r13.build169(m, retire=("E2", "E3", "E4"))), HELD, m)

    def test_precision_and_recall_with_counts_and_the_other_orders_stay_held(self):
        for m in r13.MODES:
            for metric in ("precision", "recall"):
                for order in ("12", "21"):
                    self.assertEqual(result(r13.build169(m, metric, order=order, by="P-rev")), HELD, (m, metric, order))
            self.assertEqual(result(r13.build169("independent", preselected=True)), HELD, m)

    def test_the_normal_controls_stay_ready(self):
        for m in r13.MODES:
            for kw in (dict(n3=1000), dict(seed5=5), dict(v2="50.1", e2_rule=None)):
                self.assertEqual(result(r13.build169(m, **kw)), ("ready", ()), (m, kw))


if __name__ == "__main__":
    unittest.main()
