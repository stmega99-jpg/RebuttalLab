"""Tests of the twelfth independent audit (A-165 ..) that are not single controls: every counterexample of tests.repro_audit13 and the normal
controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round adds its
section."""
import unittest

from refeval import evaluate

from . import repro_audit13 as r13


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


HELD = ("draft_only", ("numeric_rounding_boundary",))


class A165ManyRetirementsKeepTheBoundary(unittest.TestCase):
    def test_every_counterexample_and_control_of_a165_is_as_expected(self):
        rows = [r for r in r13.run_all() if r["id"] == "A-165"]
        self.assertEqual(len(rows), 288)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_duplicate_and_the_retired_runs_are_held_whatever_the_order_the_recorder_the_reason_and_the_aggregation(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for v in ("50.5", "49.5"):
                    verdicts = set()
                    for by in ("P-author", "P-rev"):
                        for order in ("12", "21"):
                            for reason in ("protocol_change", "data_entry_error", "relevance_changed"):
                                for retire in (("E2", "E3"), ("E2", "E3", "E4")):
                                    verdicts.add(result(r13.build165(m, agg, v, "A", retire, reason, by, order)))
                            verdicts.add(result(r13.build165(m, agg, v, "B", ("E2", "E3"), "duplicate_registration", by, order)))
                    self.assertEqual(verdicts, {HELD}, (m, agg, v))

    def test_one_retirement_alone_is_held_as_before(self):
        for m in r13.MODES:
            for retire in (("E2",), ("E3",), ("E3", "E4")):
                self.assertEqual(result(r13.build165(m, "mean", "50.5", "A", retire)), HELD, (m, retire))

    def test_the_normal_controls_are_ready_in_every_order(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for order in ("12", "21"):
                    self.assertEqual(result(r13.build165(m, agg, "50.1", "A", ("E2", "E3"), order=order)), ("ready", ()), (m, agg, order))
                    for v in ("50.5", "49.5"):
                        self.assertEqual(result(r13.build165(m, agg, v, "A", ("E2", "E3"), e2_rule="nearest_even", order=order)), ("ready", ()), (m, agg, v))
                        self.assertEqual(result(r13.build165(m, agg, v, "A", ("E2", "E3"), order=order, corrected=True)), ("ready", ()), (m, agg, v))


if __name__ == "__main__":
    unittest.main()
