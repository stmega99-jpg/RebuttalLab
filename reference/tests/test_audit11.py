"""Tests of the eleventh independent audit (A-160 .. A-164) that are not single controls: every counterexample of tests.repro_audit12 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict. Each stage of the round
adds its section."""
import json
import pathlib
import unittest

from refeval import evaluate

from . import repro_audit11 as r11
from . import repro_audit12 as r12


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A161RetirementsKeepTheEvaluatedItems(unittest.TestCase):
    def test_every_counterexample_and_control_of_a161_is_as_expected(self):
        rows = [r for r in r12.run_all() if r["id"] == "A-161"]
        self.assertEqual(len(rows), 566)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_retirements_of_several_observations_are_held_whatever_their_order_the_recorder_and_the_reason(self):
        for m in r12.MODES:
            for metric in ("precision", "recall", "f1"):
                for sel in r12.SEL161:
                    verdicts = set()
                    for by in ("P-author", "P-rev"):
                        for order in ("12", "21"):
                            for reason in ("protocol_change", "data_entry_error", "relevance_changed"):
                                verdicts.add(result(r12.build161(m, metric, sel, "A", reason3=reason, by=by, order=order)))
                    self.assertEqual(verdicts, {("draft_only", ("numeric_sample_size_differs",))}, (m, metric, sel))

    def test_the_candidates_of_two_observations_each_holding_a_count_are_held_together_and_alone(self):
        for m in r12.MODES:
            for metric in ("precision", "recall", "f1"):
                for sel in ("best_of_runs", "group_statistic:max"):
                    for retire in (("E2", "E4"), ("E4", "E2"), ("E2",), ("E4",), ()):
                        self.assertEqual(result(r12.build161(m, metric, sel, "B", retire=retire)), ("draft_only", ("numeric_sample_size_differs",)),
                                         (m, metric, sel, retire))

    def test_the_same_count_is_ready_and_the_accuracy_stop_is_kept(self):
        for m in r12.MODES:
            for metric in ("precision", "recall", "f1", "accuracy"):
                for sel in ("best_of_runs", "group_statistic:max"):
                    self.assertEqual(result(r12.build161(m, metric, sel, "B", retire=("E2", "E4"), n2=1000, n4=1000)), ("ready", ()), (m, metric, sel))
                    self.assertEqual(result(r12.build161(m, metric, sel, "A", n3=1000)), ("ready", ()), (m, metric, sel))
            for sel in ("best_of_runs", "group_statistic:mean"):
                self.assertEqual(result(r12.build161(m, "accuracy", sel, "A")), ("draft_only", ("numeric_sample_size_differs",)), (m, sel))


class A162TheRecomputedBoundaryIsKept(unittest.TestCase):
    def test_every_counterexample_and_control_of_a162_is_as_expected(self):
        rows = [r for r in r12.run_all() if r["id"] == "A-162"]
        self.assertEqual(len(rows), 100)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_duplicate_of_unknown_rounding_keeps_the_boundary_whatever_the_reason_the_recorder_and_the_value(self):
        for m in r12.MODES:
            for agg in ("mean", "median"):
                for v in ("50.5", "49.5"):
                    for by in ("P-author", "P-rev"):
                        for reason in ("duplicate_registration", "data_entry_error", "protocol_change", "relevance_changed", None):
                            self.assertEqual(result(r12.build162(m, agg, v, retire=reason, by=by)), ("draft_only", ("numeric_rounding_boundary",)), (m, agg, v, by, reason))

    def test_a_known_rule_an_interior_value_and_a_formal_correction_are_ready(self):
        for m in r12.MODES:
            for agg in ("mean", "median"):
                for v in ("50.5", "49.5"):
                    self.assertEqual(result(r12.build162(m, agg, v, e2_rule="nearest_even")), ("ready", ()), (m, agg, v))
                    self.assertEqual(result(r12.build162(m, agg, v, corrected=True)), ("ready", ()), (m, agg, v))
                self.assertEqual(result(r12.build162(m, agg, "50.0")), ("ready", ()), (m, agg))


if __name__ == "__main__":
    unittest.main()


class A160RetiredIdReuseFromTheHistory(unittest.TestCase):
    def test_every_counterexample_and_control_of_a160_is_as_expected(self):
        rows = [r for r in r12.run_all() if r["id"] == "A-160"]
        self.assertEqual(len(rows), 192)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_the_reuse_is_reported_whether_the_fact_or_its_element_is_removed_and_whatever_the_order_reason_and_recorder(self):
        for m in r12.MODES:
            for sel in r12.SEL160:
                verdicts = set()
                for delete in ("fact", "element"):
                    for by in ("P-author", "P-rev"):
                        for why in ("duplicate_registration", "data_entry_error"):
                            for order in ("12", "21"):
                                verdicts.add(result(r12.build160(m, sel, delete, why, by, order)))
                self.assertEqual(verdicts, {("blocked", ("evidence_resolution_invalid",))}, (m, sel))

    def test_the_restored_original_content_is_a_new_node_and_a_note_or_an_identical_version_is_not(self):
        for m in r12.MODES:
            for sel in r12.SEL160:
                for delete in ("fact", "element"):
                    self.assertEqual(result(r12.build160(m, sel, delete, v3="restore")), ("blocked", ("evidence_resolution_invalid",)), (m, sel, delete))
                    self.assertEqual(result(r12.build160(m, sel, delete, v2="note", retire2=False)), ("ready", ()), (m, sel, delete))
                    self.assertEqual(result(r12.build160(m, sel, delete, v2="same", retire2=False)), ("ready", ()), (m, sel, delete))

    def test_an_unregistered_current_version_of_a_reused_retired_id_is_a_later_node(self):
        # the last registered node (version 1) is retired, the current version 2 has no register row: the reuse and the missing row are both reported
        for m in r12.MODES:
            self.assertEqual(result(r12.build160_unregistered(m)), ("blocked", ("evidence_register_entry_missing", "evidence_resolution_invalid")), m)

    def test_the_reuse_does_not_depend_on_the_hold_of_a_vanished_retired_record(self):
        # a second retired content that is kept as a current fact is judged by the same history check
        self.assertIn("evidence_resolution_invalid", r12.evaluate(r12.build160("self_confirmed", "none", "fact"))["reason_codes"])


class A163StatedConditionUnknownElsewhere(unittest.TestCase):
    def test_every_counterexample_and_control_of_a163_is_as_expected(self):
        rows = [r for r in r12.run_all() if r["id"] == "A-163"]
        self.assertEqual(len(rows), 492)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])

    def test_twelve_shown_hidden_pairs_and_both_modes_give_the_288_conditions(self):
        self.assertEqual(len(r12.PAIRS163), 12)
        self.assertEqual(len(r12.PAIRS163) * len(r12.MODES) * len(r12.STATES163) * len(r12.HID163), 288)

    def test_an_unknown_or_not_applicable_stated_condition_elsewhere_holds_the_competition(self):
        for m in r12.MODES:
            for p, q in r12.PAIRS163:
                for st in ("unknown", "not_applicable"):
                    for hid in r12.HID163:
                        self.assertEqual(result(r12.build163(m, p, q, st, hid)), ("draft_only", ("numeric_condition_unreviewed",)), (m, p, q, st, hid))

    def test_a_known_other_value_excludes_and_the_same_value_is_the_ordinary_check(self):
        for m in r12.MODES:
            for p, q in r12.PAIRS163:
                for hid in r12.HID163:
                    self.assertEqual(result(r12.build163(m, p, q, "known", hid)), ("ready", ()), (m, p, q, hid))
                self.assertEqual(result(r12.build163(m, p, q, "same", "same")), ("draft_only", ("numeric_selection_undisclosed",)), (m, p, q))
                self.assertEqual(result(r12.build163(m, p, q, "same", "other")), ("draft_only", ("numeric_condition_unreviewed",)), (m, p, q))

    def test_compatible_values_are_not_held(self):
        for m in r12.MODES:
            for p, q in r12.PAIRS163:
                for st in ("unknown", "not_applicable", "known"):
                    self.assertEqual(result(r12.build163(m, p, q, st, "same", v2="50.0")), ("ready", ()), (m, p, q, st))

    def test_with_several_stated_conditions_one_clear_difference_excludes_the_record(self):
        for m in r12.MODES:
            for p, q, a in (("setting", "time_id", "dataset_version"), ("population_id", "time_id", "setting")):
                for st in ("unknown", "not_applicable", "same"):
                    self.assertEqual(result(r12.build163(m, p, q, st, "same", also=a, also_state="known")), ("ready", ()), (m, p, a, st))
                    for ast in ("unknown", "not_applicable"):
                        self.assertEqual(result(r12.build163(m, p, q, st, "same", also=a, also_state=ast)), ("draft_only", ("numeric_condition_unreviewed",)), (m, p, a, st, ast))

    def test_two_records_that_conflict_through_a_stated_condition_left_unknown_are_held(self):
        for m in r12.MODES:
            for p, q in r12.PAIRS163:
                self.assertEqual(result(r12.build163_pair(m, p, q)), ("draft_only", ("numeric_condition_unreviewed",)), (m, p, q))
                self.assertEqual(result(r12.build163_pair(m, p, q, "known", "known")), ("ready", ()), (m, p, q))
                self.assertEqual(result(r12.build163_pair(m, p, q, v2="50.0", v3="50.0")), ("ready", ()), (m, p, q))


class A156RulingTheHoldTextSaysHowToRestore(unittest.TestCase):
    """Eleventh audit, ruling on A-156: the register kind field is not added (future work, SPEC 13.23). The detail of the hold for a vanished retired
    record says how to resolve it: keep or restore the original literature record under the same ID and approve again; nothing is inferred."""

    def test_the_detail_names_the_way_to_restore_and_that_nothing_is_inferred(self):
        for m in r11.MODES:
            r = evaluate(r11.build156(m, "only_result", "P-rev"))
            details = [x["detail"] for x in r["reasons"] if x["code"] == "numeric_selection_undisclosed" and x["refs"].get("retired_absent")]
            self.assertEqual(len(details), 1, m)
            for phrase in ("restore the original record, whatever its kind", "keep the original literature record", "under the same ID in a later version", "approved again", "never inferred"):
                self.assertIn(phrase, details[0], (m, phrase))

    def test_the_verdict_and_the_reason_do_not_change_with_the_text(self):
        self.assertEqual(result(r11.build156("independent", "none", "P-author")), ("draft_only", ("numeric_selection_undisclosed",)))


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy10: the inputs of tests.repro_audit12 that the audited commit 35a56f7 (p1b-1.10, ref-numeric-9) judged ready, built and approved there and
    passed unchanged to the corrected evaluator: 724 counterexamples (false ready: A-161 408, A-162 64, A-160 144, A-163 108) and 302 normal controls
    (A-161 32, A-162 28, A-160 32, A-163 210). The over-holds, the missing-reason cases and the cases already held on 35a56f7 are not in the file."""

    def rows(self):
        return json.loads((HERE / "legacy10" / "frozen_35a56f7_audit12.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (1026, 724))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        by = {}
        for r in rows:
            by[(r["id"], r["counterexample"])] = by.get((r["id"], r["counterexample"]), 0) + 1
        self.assertEqual(by, {("A-161", True): 408, ("A-162", True): 64, ("A-160", True): 144, ("A-163", True): 108,
                              ("A-161", False): 32, ("A-162", False): 28, ("A-160", False): 32, ("A-163", False): 210})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-9", "p1b-1.10")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-11", "p1b-1.12"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Same generator twice: identical. The scientific input and the register frozen at 35a56f7 against the one built now: identical.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        rows = self.rows()
        cases = r12.CASES
        self.assertEqual(sum(cases[r["index"]][2]() == cases[r["index"]][2]() for r in rows), 1026)
        self.assertEqual(sum(science(cases[r["index"]][2]()) == science(r["input"]) for r in rows), 1026)
        self.assertEqual(sum(cases[r["index"]][2]() == r["input"] for r in rows), 0)
        self.assertEqual({cases[r["index"]][1] for r in rows}, {r["name"] for r in rows})

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        now = r12.run_all()
        for row in self.rows():
            self.assertFalse(now[row["index"]]["established"], row["name"])
            if not row["counterexample"]:
                self.assertEqual(now[row["index"]]["submission"], "ready", row["name"])
