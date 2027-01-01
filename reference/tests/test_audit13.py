"""Tests of the thirteenth independent audit (A-170 ..) that are not single controls: every counterexample of tests.repro_audit14 and the normal
controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round adds its
section."""
import json
import pathlib
import unittest

from refeval import evaluate

from . import repro_audit13 as r13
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


SRC_MISMATCH = ("blocked", ("numeric_source_record_mismatch",))


class A171MateCitedPrimary(unittest.TestCase):
    def test_every_counterexample_and_control_of_a171_is_as_expected(self):
        rows = [r for r in r14.run_all() if r["id"] == "A-171"]
        self.assertEqual(len(rows), 186)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_count_of_the_primary_named_by_a_mate_is_checked_whichever_mate_is_bound(self):
        for m in r14.MODES:
            for n1 in (5000, 10000):
                for s4 in (False, True):
                    verdicts = {result(r14.build171(m, "A", bind, n1=n1, s4=s4)) for bind in ("S1", "S3")}
                    self.assertEqual(verdicts, {SRC_MISMATCH}, (m, n1, s4))

    def test_the_boundary_with_the_primary_named_by_a_mate_is_kept_whichever_mate_is_bound(self):
        for m in r14.MODES:
            for pv in ("74.845", "74.835"):
                verdicts = {result(r14.build171(m, "B", bind, p_value=pv)) for bind in ("S1", "S3")}
                self.assertEqual(verdicts, {HELD}, (m, pv))

    def test_a_retired_mate_still_names_its_primary_whatever_the_reason_and_the_recorder(self):
        for m in r14.MODES:
            for reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed"):
                for by in ("P-author", "P-rev"):
                    self.assertEqual(result(r14.build171(m, "A", "S1", retire=reason, by=by)), SRC_MISMATCH, (m, reason, by))
                    self.assertEqual(result(r14.build171(m, "B", "S1", retire=reason, by=by)), HELD, (m, reason, by))

    def test_a_mate_withdrawn_by_its_source_or_formally_corrected_is_left_out(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build171(m, "A", "S1", retire="withdrawn_by_source")), READY, m)
            self.assertEqual(result(r14.build171(m, "B", "S1", retire="withdrawn_by_source")), READY, m)
            self.assertEqual(result(r14.build171(m, "A", "S1", n2=5000, corrected=True)), READY, m)

    def test_an_observation_that_names_no_primary_is_not_forced_to_and_a_matching_primary_is_ready(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build171(m, "A", "S1", s3_cp=False)), READY, m)
            for bind in ("S1", "S3"):
                self.assertEqual(result(r14.build171(m, "A", bind, n2=5000)), READY, (m, bind))
                self.assertEqual(result(r14.build171(m, "B", bind, p_value="74.840")), READY, (m, bind))
                self.assertEqual(result(r14.build171(m, "B", bind, rule="nearest_even")), READY, (m, bind))

    def test_a_primary_of_a_mate_that_is_withdrawn_measures_something_else_or_is_not_cited_is_not_used(self):
        for m in r14.MODES:
            for over in (dict(retire_primary="withdrawn_by_source"), dict(p_dataset="other-set"), dict(cite_primary=False)):
                self.assertEqual(result(r14.build171(m, "A", "S1", **over)), READY, (m, over))

    def test_the_constraints_of_every_mate_count_not_only_those_of_the_bound_record_and_a_value_contradiction_is_kept(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build171(m, "A", "S1", s1_items=False)), SRC_MISMATCH, m)
            self.assertIn("numeric_source_record_mismatch", result(r14.build171(m, "B", "S1", p_value="70.00"))[1], m)

    def test_a_primary_that_was_retired_is_no_primary_of_the_observation(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build171(m, "A", "S1", retire_primary="protocol_change")), READY, m)

    def test_the_printing_of_the_primary_named_by_a_mate_is_not_promoted_to_the_bound_record(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build171(m, "C", "S1")), READY, m)

    def test_the_primary_of_a_mate_does_not_promote_the_provenance_or_the_printing_of_the_bound_record(self):
        # S1 cites no primary of its own: its extra digits, its check and its qualification are judged from its own record, so only the explicit numbers matter
        for m in r14.MODES:
            r = evaluate(r14.build171(m, "A", "S1"))
            self.assertEqual(sorted(r["reason_codes"]), ["numeric_source_record_mismatch"])
            details = " ".join(x["detail"] for x in r["reasons"])
            self.assertIn("another record of its observation", details)


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy12: the inputs of tests.repro_audit14 that the audited commit 8391b8b (p1b-1.12, ref-numeric-11) judged ready, built and approved there and
    passed unchanged to the corrected evaluator: 464 counterexamples (false ready: A-170 104, A-171 110, A-172 136, A-174 114; A-173 has none, its cases
    are over-holds) and 206 normal controls (A-170 60, A-171 62, A-172 48, A-173 8, A-174 28). The over-holds, the missing-reason cases and the cases
    already held on 8391b8b are not in the file."""

    def rows(self):
        return json.loads((HERE / "legacy12" / "frozen_8391b8b_audit14.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (670, 464))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        by = {}
        for r in rows:
            by[(r["id"], r["counterexample"])] = by.get((r["id"], r["counterexample"]), 0) + 1
        self.assertEqual(by, {("A-170", True): 104, ("A-171", True): 110, ("A-172", True): 136, ("A-174", True): 114,
                              ("A-170", False): 60, ("A-171", False): 62, ("A-172", False): 48, ("A-173", False): 8, ("A-174", False): 28})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-11", "p1b-1.12")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-12", "p1b-1.13"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Scientific input and register: identical between the trees (the same builders). Registry of the construction: the same labels and indexes.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        rows = self.rows()
        cases = r14.CASES
        self.assertEqual(sum(cases[r["index"]][2]() == cases[r["index"]][2]() for r in rows), 670)
        self.assertEqual(sum(science(cases[r["index"]][2]()) == science(r["input"]) for r in rows), 670)
        self.assertEqual(sum(cases[r["index"]][2]() == r["input"] for r in rows), 0)
        self.assertEqual({cases[r["index"]][1] for r in rows}, {r["name"] for r in rows})

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        now = r14.run_all()
        for row in self.rows():
            self.assertFalse(now[row["index"]]["established"], row["name"])
            if not row["counterexample"]:
                self.assertEqual(now[row["index"]]["submission"], "ready", row["name"])


UNREV = ("draft_only", ("numeric_condition_unreviewed",))


class A172CommonValueAcrossConditions(unittest.TestCase):
    def test_every_counterexample_and_control_of_a172_is_as_expected(self):
        rows = [r for r in r14.run_all() if r["id"] == "A-172"]
        self.assertEqual(len(rows), 400)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_three_records_that_meet_pair_by_pair_are_held_whichever_is_bound_the_item_the_order_and_the_selection(self):
        for m in r14.MODES:
            for d in r14.ITEMS172:
                for sel in ("none", "preselected_run"):
                    for order in ("123", "321", "213"):
                        verdicts = {result(r14.build172(m, d, selection=sel, order=order, bind=b)) for b in (1, 2, 3)}
                        self.assertEqual(verdicts, {UNREV}, (m, d, sel, order))

    def test_three_different_conditions_are_held_whichever_is_bound(self):
        for m in r14.MODES:
            self.assertEqual({result(r14.build172(m, "setting", ("A", "B", "C"), bind=b)) for b in (1, 2, 3)}, {UNREV}, m)

    def test_a_common_value_or_a_condition_the_sentence_names_stays_ready(self):
        for m in r14.MODES:
            for b in (1, 2, 3):
                self.assertEqual(result(r14.build172(m, "setting", ns=(202, 206, 10404), bind=b)), READY, (m, b))
                self.assertEqual(result(r14.build172(m, "setting", bind=b, stated=True)), READY, (m, b))

    def test_the_conditions_all_equal_are_the_ordinary_selection_check(self):
        for m in r14.MODES:
            for b in (1, 2, 3):
                self.assertEqual(result(r14.build172(m, "setting", ("A", "A", "A"), bind=b)), ("draft_only", ("numeric_selection_undisclosed",)), (m, b))

    def test_a_retired_record_that_still_constrains_keeps_the_hold(self):
        for m in r14.MODES:
            for by in ("P-author", "P-rev"):
                self.assertEqual(result(r14.build172(m, "setting", retire=(3,), by=by, reason="protocol_change")), UNREV, (m, by))

    def test_a_large_denominator_is_never_enumerated(self):
        import time
        start = time.time()
        self.assertEqual(result(r14.build172("self_confirmed", "setting", ns=(202, 206, 99999989), bind=1)), UNREV)
        self.assertLess(time.time() - start, 60)

    def test_a_record_of_unknown_identity_in_another_condition_is_not_taken_as_another_observation(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build172(m, "setting", seeds=(1, 1, 3), bind=1)), READY, m)

    def test_a_set_that_cannot_agree_on_its_own_is_the_selection_check_and_no_second_condition_reason(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build172(m, "setting", ns=(202, 206, 10405), v3="80", bind=2)), ("draft_only", ("numeric_selection_undisclosed",)), m)

    def test_a_record_of_unknown_identity_of_another_condition_is_still_compared_with_the_set_that_must_agree(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build172_unknown(m)), UNREV, m)
            self.assertEqual(result(r14.build172_unknown(m, v2="50.0")), UNREV, m)
            self.assertEqual(result(r14.build172_unknown(m, v4="49.9")), READY, m)


HELD173 = ("draft_only", ("numeric_competing_candidate",))


class A173FormalCorrectionAndWithdrawal(unittest.TestCase):
    def test_every_counterexample_and_control_of_a173_is_as_expected(self):
        rows = [r for r in r14.run_all() if r["id"] == "A-173"]
        self.assertEqual(len(rows), 102)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_record_replaced_by_a_formal_correction_is_not_another_observation_of_the_comparison(self):
        for m in r14.MODES:
            for metric in ("f1", "precision", "recall"):
                for by in ("P-author", "P-rev"):
                    for order in ("12", "21"):
                        self.assertEqual(result(r14.build173a(m, metric, by=by, order=order)), READY, (m, metric, by, order))
                self.assertEqual(result(r14.build173a(m, metric, preselected=True)), READY, (m, metric))
                self.assertEqual(result(r14.build173a(m, metric, e6_first=True)), READY, (m, metric))

    def test_a_correction_that_keeps_the_count_an_ordinary_retirement_and_a_live_record_keep_the_hold(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build173a(m, e6_n=2000)), HELD173, m)
            for why in ("protocol_change", "relevance_changed", "data_entry_error", "withdrawn_by_source"):
                self.assertEqual(result(r14.build173a(m, e3_retire=why)), HELD173, (m, why))
            self.assertEqual(result(r14.build173a(m, e3_retire=None)), HELD173, m)

    def test_the_needed_holds_of_the_a161_and_a169_configurations_stay(self):
        for m in r14.MODES:
            self.assertEqual(result(r14.build173a(m, e3_retire=None)), HELD173, m)
            self.assertEqual(result(r13.build169(m)), HELD173, m)
            self.assertEqual(result(r13.build169(m, retire=("E2", "E3", "E4"))), HELD173, m)

    def test_a_literature_record_withdrawn_by_its_source_is_no_candidate_of_the_retirement_of_a_mate(self):
        for m in r14.MODES:
            for s4 in ("items", "value"):
                for by in ("P-author", "P-rev"):
                    for order in ("12", "21"):
                        self.assertEqual(result(r14.build173b(m, s4, by=by, order=order)), READY, (m, s4, by, order))
            self.assertEqual(result(r14.build173b(m, with_s4=False)), READY, m)

    def test_another_retirement_of_the_literature_record_still_constrains(self):
        for m in r14.MODES:
            for s4 in ("items", "value"):
                for why in ("protocol_change", "duplicate_registration", "relevance_changed"):
                    r = result(r14.build173b(m, s4, reason4=why))
                    self.assertNotEqual(r[0], "ready", (m, s4, why))
                    self.assertIn("numeric_competing_candidate", r[1], (m, s4, why))


HELD174 = ("draft_only", ("numeric_condition_unreviewed",))


class A174ObservationRelationAcrossConditions(unittest.TestCase):
    def test_every_counterexample_and_control_of_a174_is_as_expected(self):
        rows = [r for r in r14.run_all() if r["id"] == "A-174"]
        self.assertEqual(len(rows), 150)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_conflict_of_records_of_other_conditions_is_found_whatever_their_run_and_seed_say(self):
        for m in r14.MODES:
            for sel in ("none", "preselected_run"):
                for order in ("23", "32"):
                    for stated, state in (("none", "unknown"), ("none", "not_applicable"), ("none", "known"), ("same", "unknown"), ("same", "not_applicable")):
                        for run in ("RUN-3", "RUN-2"):       # RUN-2 seed 1: the run, the seed and the protocol of E2, the relation says `same`
                            self.assertEqual(result(r14.build174(m, stated, state, run, selection=sel, order=order)), HELD174, (m, sel, order, stated, state, run))
                    for state in ("known", "unknown", "not_applicable"):
                        self.assertEqual(result(r14.build174(m, "none", state, e2_setting="C", selection=sel, order=order)), HELD174, (m, sel, order, state))

    def test_two_records_of_other_conditions_that_are_distinct_runs_with_no_common_value_are_still_a_conflict(self):
        for m in r14.MODES:
            for e3 in ("B", "C"):
                r = result(r14.build174b(m, e3))
                self.assertEqual(r[0], "draft_only", (m, e3))
                self.assertIn("numeric_condition_unreviewed", r[1], (m, e3))

    def test_the_set_of_a172_keeps_its_scope_of_known_other_observations(self):
        """The decision of A-172 stays: only records that are KNOWN other observations form the set with the records that must agree. The relation is asked again
        only for a pair of records of the one measure (A-174); equal seeds of a record of another condition and the bound one are not made `distinct` here."""
        for m in r14.MODES:
            self.assertEqual(result(r14.build172(m, "setting", seeds=(1, 1, 3), bind=1)), READY, m)

    def test_values_that_agree_and_a_sentence_that_names_the_condition_stay_ready(self):
        for m in r14.MODES:
            for stated, state in (("none", "unknown"), ("none", "not_applicable"), ("none", "known"), ("same", "unknown"), ("same", "not_applicable")):
                for run in ("RUN-3", "RUN-2"):
                    self.assertEqual(result(r14.build174(m, stated, state, run, v3="50.0")), READY, (m, stated, state, run))
            for run in ("RUN-3", "RUN-2"):
                self.assertEqual(result(r14.build174(m, "same", "known", run)), READY, (m, run))
            self.assertEqual(result(r14.build174(m, "same", "known", e2_setting="C")), READY, m)      # A-159: explicit other conditions are out
            self.assertEqual(result(r14.build174(m, "none", "known", e2_setting="C", v3="50.0")), READY, m)

    def test_the_same_condition_keeps_the_ordinary_selection_check_and_the_relation_of_one_measure_is_unchanged(self):
        for m in r14.MODES:
            for run in ("RUN-3", "RUN-2"):
                r = result(r14.build174(m, "none", "same", run))
                self.assertNotEqual(r[0], "ready", (m, run))
                self.assertNotIn("numeric_condition_unreviewed", r[1], (m, run))

    def test_a_retired_record_of_another_condition_that_stays_in_a_still_constrains(self):
        for m in r14.MODES:
            for by in ("P-author", "P-rev"):
                for order in ("23", "32"):
                    self.assertEqual(result(r14.build174(m, "none", "known", "RUN-2", order=order, retire=("E3",), by=by)), HELD174, (m, by, order))
            self.assertEqual(result(r14.build174(m, "none", "known", "RUN-2", retire=("E3",), by="P-rev", reason="duplicate_registration")), HELD174, m)


if __name__ == "__main__":
    unittest.main()
