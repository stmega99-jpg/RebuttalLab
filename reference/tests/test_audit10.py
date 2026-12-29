"""Tests of the tenth independent audit (A-155 .. A-159) that are not single controls: every counterexample of tests.repro_audit11 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round
adds its section."""
import json
import pathlib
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


class A159StatedAndUnshownConditions(unittest.TestCase):
    def test_every_counterexample_and_control_of_a159_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "A-159"]
        self.assertEqual(len(rows), 208)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_record_clearly_other_than_the_stated_condition_does_not_compete_through_another_unshown_condition(self):
        self.assertEqual(len(r11.PAIRS159), 12)
        for m in r11.MODES:
            for p, q in r11.PAIRS159:
                self.assertEqual(result(r11.build159(m, p, q)), ("ready", ()), (m, p, q))
                self.assertEqual(result(r11.build159(m, p, q, e2=("49.9", "A", "Y"))), ("ready", ()), (m, p, q))

    def test_records_of_the_stated_condition_unknown_conditions_and_unstated_conditions_keep_their_checks(self):
        cu = ("draft_only", ("numeric_condition_unreviewed",))
        for m in r11.MODES:
            for p, q in r11.PAIRS159:
                self.assertEqual(result(r11.build159(m, p, q, qualified=False)), cu, (m, p, q))
                self.assertEqual(result(r11.build159(m, p, q, e2=("49.9", "A", "Y"), e3=("50.1", "A", "Z"))), cu, (m, p, q))
                self.assertEqual(result(r11.build159(m, p, q, e1=("50.0", "exact"), e2=("49.9", "A", "Y"))), cu, (m, p, q))
                self.assertEqual(result(r11.build159(m, p, q, e2=("49.9", "unknown", "Y"), e3=("50.1", "unknown", "Z"))), cu, (m, p, q))
                sub, codes = result(r11.build159(m, p, q, e3=("50.1", "B", "Y"), same_run=True))
                self.assertEqual((sub, "numeric_fact_contradiction" in codes), ("blocked", True), (m, p, q))

    def test_the_condition_not_shown_at_all_stays_as_the_specification_has_it(self):
        for m in r11.MODES:
            for p in r11.ITEMS159:
                q = "population_id" if p != "population_id" else "time_id"
                self.assertEqual(result(r11.build159(m, p, q, e1=("75", "round"), e2=("74.6", "B", "X"), e3=("75.4", "C", "X"), qualified=False))[0], "draft_only")
                self.assertEqual(result(r11.build159(m, p, q, e1=("75", "round"), e2=("74.6", "B", "X"), e3=("74.6", "C", "X"), qualified=False)), ("ready", ()))


class Ruling1ReleasePathsAndRuling2Counts(unittest.TestCase):
    def test_every_release_path_and_count_control_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] in ("R-1", "R-2")]
        self.assertEqual(len(rows), 36)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_removed_rounded_duplicate_is_held_until_the_content_is_restored_and_approved_again(self):
        for m in r11.MODES:
            for by in ("P-author", "P-rev"):
                self.assertEqual(result(r11.build_release(m, "kept", by)), ("ready", ()))
                self.assertEqual(result(r11.build_release(m, "removed", by)), ("draft_only", ("numeric_selection_undisclosed",)), (m, by))
                for how in ("restored_same_id", "restored_new_id", "restored_new_element"):
                    self.assertEqual(result(r11.build_release(m, how, by)), ("ready", ()), (m, by, how))
                sub, codes = result(r11.build_release(m, "lost_other", by))
                self.assertEqual((sub, "evidence_resolution_invalid" in codes), ("blocked", True), (m, by))

    def test_a_true_duplicate_that_supplies_the_count_is_ready_with_and_without_its_retirement(self):
        for m in r11.MODES:
            for n1 in (None, 1000):
                for retire in (True, False):
                    self.assertEqual(result(r11.build_counts(m, n1, retire=retire)), ("ready", ()), (m, n1, retire))


class Ruling5TrustBoundaryOfAFormalCorrection(unittest.TestCase):
    """A 90 % of another run formally corrected to 74.84 %: the evaluator trusts the correction (not redesigned in the tenth audit)."""

    def test_every_correction_case_is_as_expected(self):
        rows = [r for r in r11.run_all() if r["id"] == "R-5"]
        self.assertEqual(len(rows), 12)
        self.assertEqual([r["label"] for r in rows if r["established"] or r["rejected"] or r["submission"] == "builder_error"], [])

    def test_none_is_ready_only_result_is_blocked_and_a_split_correction_to_dev_makes_it_ready_for_both_recorders_and_modes(self):
        for m in r11.MODES:
            for by in ("P-author", "P-rev"):
                self.assertEqual(result(r11.build_correction(m, "none", by)), ("ready", ()), (m, by))
                self.assertEqual(result(r11.build_correction(m, "only_result", by)), ("blocked", ("numeric_selection_conflict",)), (m, by))
                self.assertEqual(result(r11.build_correction(m, "only_result", by, split_to="dev")), ("ready", ()), (m, by))


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy9: the inputs of tests.repro_audit11 that the audited commit b401a1f (p1b-1.9, ref-numeric-8) judged ready, built and approved there and
    passed unchanged to the corrected evaluator: 138 counterexamples (false ready: A-155 80, A-156 20, A-157 14, A-158 24) and 100 normal controls.
    The 48 A-159 over-holds and the 6 A-158 missing-reason cases are not ready on b401a1f and so are not in the file."""

    def rows(self):
        return json.loads((HERE / "legacy9" / "frozen_b401a1f_audit11.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (238, 138))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-8", "p1b-1.9")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-10", "p1b-1.11"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Same generator twice: identical. The scientific input and the register frozen at b401a1f against the one built now: identical.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        rows = self.rows()
        cases = r11.CASES
        self.assertEqual(sum(cases[r["index"]][2]() == cases[r["index"]][2]() for r in rows), 238)
        self.assertEqual(sum(science(cases[r["index"]][2]()) == science(r["input"]) for r in rows), 238)
        self.assertEqual(sum(cases[r["index"]][2]() == r["input"] for r in rows), 0)
        self.assertEqual({cases[r["index"]][1] for r in rows}, {r["name"] for r in rows})

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        now = r11.run_all()
        for row in self.rows():
            self.assertFalse(now[row["index"]]["established"], row["name"])
            if not row["counterexample"]:
                self.assertEqual(now[row["index"]]["submission"], "ready", row["name"])


if __name__ == "__main__":
    unittest.main()
