"""Tests of the thirteenth independent audit (A-170 ..) that are not single controls: every counterexample of tests.repro_audit14 and the normal
controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round adds its
section."""
import unittest

from refeval import evaluate

from . import repro_audit14 as r14


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


HELD = ("draft_only", ("numeric_rounding_boundary",))
READY = ("ready", ())


class A170UnboundAggregateBoundary(unittest.TestCase):
    def test_every_counterexample_and_control_of_a170_is_as_expected(self):
        rows = [r for r in r14.run_all() if r["id"] == "A-170"]
        self.assertEqual(len(rows), 188)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_boundary_is_found_whichever_record_is_bound_the_group_the_mode_and_the_aggregation(self):
        for m in r14.MODES:
            for agg in ("mean", "median"):
                for v in ("50.5", "49.5"):
                    verdicts = {result(r14.build170(m, agg, bind, v)) for bind in ("g1", "g2", "single")}
                    self.assertEqual(verdicts, {HELD}, (m, agg, v))
            for agg in ("max", "min"):
                self.assertEqual(result(r14.build170(m, agg, "single", "50.5")), HELD, (m, agg))

    def test_the_boundary_does_not_depend_on_which_group_carries_the_unknown_rule(self):
        for m in r14.MODES:
            for bind in ("g1", "g2", "single"):
                self.assertEqual(result(r14.build170(m, "mean", bind, "50.5", g1_rule="nearest_unspecified", g2_rule="nearest_even")), HELD, (m, bind))

    def test_the_retirement_of_a_constituent_duplicate_keeps_the_boundary_whatever_the_recorder_and_the_order(self):
        for m in r14.MODES:
            for retire in ("dup", "dup2"):
                for by in ("P-author", "P-rev"):
                    for order in ("12", "21"):
                        self.assertEqual(result(r14.build170(m, "median", "g1", "49.5", retire=retire, by=by, order=order)), HELD, (m, retire, by, order))

    def test_an_interior_value_or_a_known_rule_stays_ready(self):
        for m in r14.MODES:
            for agg in ("mean", "median"):
                for bind in ("g1", "g2", "single"):
                    self.assertEqual(result(r14.build170(m, agg, bind, "50.1")), READY, (m, agg, bind))
                    self.assertEqual(result(r14.build170(m, agg, bind, "50.5", g2_rule="nearest_even")), READY, (m, agg, bind))

    def test_an_aggregate_with_a_missing_constituent_run_is_not_recomputed_for_the_boundary(self):
        for m in r14.MODES:
            for agg in ("mean", "median"):
                r = evaluate(r14.build170(m, agg, "g1", "50.5", skip=("E22",)))
                self.assertNotIn("numeric_rounding_boundary", r["reason_codes"], (m, agg))

    def test_the_boundary_of_the_bound_aggregate_is_reported_once(self):
        for m in r14.MODES:
            r = evaluate(r14.build170(m, "mean", "g2", "50.5"))
            self.assertEqual(len([x for x in r["reasons"] if x["code"] == "numeric_rounding_boundary"]), 1, m)

    def test_the_reported_detail_names_the_aggregate_record(self):
        r = evaluate(r14.build170("independent", "mean", "g1", "50.5"))
        details = [x["detail"] for x in r["reasons"] if x["code"] == "numeric_rounding_boundary"]
        self.assertEqual(len(details), 1)
        self.assertIn("E20/F20", details[0])
        self.assertIn("nearest_unspecified", details[0])


if __name__ == "__main__":
    unittest.main()
