"""Tests of the tenth independent audit (A-155 .. A-159) that are not single controls: every counterexample of tests.repro_audit11 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round
adds its section."""
import unittest

from refeval import evaluate

from . import repro_audit11 as r11


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A155RetiredIdReused(unittest.TestCase):
    def test_every_counterexample_and_control_of_a155_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-155"]
        self.assertEqual(len(rows), 172)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_second_retirement_of_the_reused_id_does_not_remove_the_reasons_of_the_first(self):
        for m in r11.MODES:
            for sel in r11.SEL155:
                for reason in ("duplicate_registration", "data_entry_error"):
                    for by in ("P-author", "P-rev"):
                        for reason2 in ("duplicate_registration", "data_entry_error", "protocol_change"):
                            for order in ("12", "21"):
                                three = result(r11.build155(m, sel, reason, by, steps=3, order=order))
                                four = result(r11.build155(m, sel, reason, by, steps=4, reason2=reason2, by2="P-author", order=order))
                                self.assertEqual(three[0], "blocked")
                                self.assertTrue(set(three[1]) <= set(four[1]), (m, sel, reason, by, reason2, order))

    def test_the_reuse_and_the_unverifiable_past_competition_are_reported_independently(self):
        r = evaluate(r11.build155("independent", "only_result", "data_entry_error", "P-rev", steps=4))
        codes = {x["code"]: x for x in r["reasons"]}
        self.assertIn("evidence_resolution_invalid", codes)
        self.assertIn("numeric_selection_undisclosed", codes)
        self.assertEqual(codes["numeric_selection_undisclosed"]["refs"]["resolution"], "RES-1")

    def test_a_note_only_change_of_a_retired_duplicate_stays_ready_and_a_return_to_the_content_is_reported(self):
        for m in r11.MODES:
            self.assertEqual(result(r11.build155(m, "only_result", "duplicate_registration", "P-rev", steps=2, note_only=True, x_same=True)), ("ready", ()))
            self.assertIn("evidence_resolution_invalid", result(r11.build155(m, "only_result", "data_entry_error", "P-rev", versions=3))[1])


class A156VanishedRecordKind(unittest.TestCase):
    def test_every_counterexample_and_control_of_a156_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-156"]
        self.assertEqual(len(rows), 64)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_vanished_record_is_held_whatever_the_current_kind_of_its_element_and_the_recorder(self):
        for m in r11.MODES:
            for sel in r11.SEL155:
                for by in ("P-author", "P-rev"):
                    for kind2, reason in (("S", "withdrawn_by_source"), ("E", "withdrawn_by_source"), ("S", "protocol_change")):
                        self.assertEqual(result(r11.build156(m, sel, by, reason=reason, kind2=kind2)),
                                         ("draft_only", ("numeric_selection_undisclosed",)), (m, sel, by, kind2, reason))

    def test_the_hold_is_the_one_of_every_other_unprovable_removal_and_names_the_resolution(self):
        r = evaluate(r11.build156("independent", "only_result", "P-rev"))
        self.assertEqual([x["refs"].get("resolution") for x in r["reasons"] if x["code"] == "numeric_selection_undisclosed"], ["RES-1"])

    def test_a_literature_fact_withdrawn_by_its_source_that_stays_in_its_element_is_judged_as_before(self):
        # unchanged by A-156 (the same verdict on b401a1f): the record is still a current fact, so its own kind is known; it does not compete
        from .repro_audit9 import lit_retired
        for m in r11.MODES:
            for by in ("P-author", "P-rev"):
                self.assertEqual(result(lit_retired(m, "withdrawn_by_source", "only_result", by)), ("draft_only", ("numeric_selection_undisclosed",)), (m, by))


class A157EvaluatedItems(unittest.TestCase):
    def test_every_counterexample_and_control_of_a157_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-157"]
        self.assertEqual(len(rows), 66)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_two_n_eval_of_one_observation_are_never_hidden_by_retiring_both_records(self):
        for m in r11.MODES:
            for metric, variant in r11.METRICS157:
                for retire in ((), ("E2",), ("E3",), ("E2", "E3")):
                    sub, codes = result(r11.build157(m, metric, variant, retire=retire))
                    self.assertEqual(sub, "blocked", (m, metric, retire))
                    self.assertIn("numeric_fact_contradiction", codes, (m, metric, retire))

    def test_the_same_n_eval_supplemented_by_retired_duplicates_stays_ready(self):
        for m in r11.MODES:
            for metric in ("precision", "recall", "f1"):
                self.assertEqual(result(r11.build157(m, metric, "per_class", n_evals=(None, 1000, 1000))), ("ready", ()), (m, metric))

    def test_a_retired_record_that_carries_the_n_eval_compared_with_another_run_is_held(self):
        for m in r11.MODES:
            for metric in ("precision", "recall", "f1"):
                sub, codes = result(r11.build157(m, metric, "per_class", retire=("E2",), other_run=True))
                self.assertNotEqual(sub, "ready")
                self.assertIn("numeric_sample_size_differs", codes)


class A158RoundingBoundary(unittest.TestCase):
    def test_every_counterexample_and_control_of_a158_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-158"]
        self.assertEqual(len(rows), 72)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_retiring_a_nearest_unspecified_duplicate_does_not_erase_the_boundary_check(self):
        for m in r11.MODES:
            for sel in r11.SEL158:
                for v in ("50.5", "49.5"):
                    for retire in (None, "duplicate_registration"):
                        sub, codes = result(r11.build158(m, sel, e1_value=v, retire=retire))
                        self.assertNotEqual(sub, "ready", (m, sel, v, retire))
                        self.assertIn("numeric_rounding_boundary", codes, (m, sel, v, retire))

    def test_a_known_rule_with_both_ends_valid_and_an_interior_value_stay_ready(self):
        for m in r11.MODES:
            for sel in r11.SEL158:
                for v in ("50.5", "49.5"):
                    self.assertEqual(result(r11.build158(m, sel, e1_value=v, e2_rule="nearest_even")), ("ready", ()), (m, sel, v))
                self.assertEqual(result(r11.build158(m, sel, e1_value="50.0")), ("ready", ()), (m, sel))
                self.assertEqual(result(r11.build158(m, sel, e1_value="50.0", retire=None)), ("ready", ()), (m, sel))


if __name__ == "__main__":
    unittest.main()
