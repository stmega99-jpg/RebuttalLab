"""Tests of the eighth independent audit (A-142 .. A-149) that are not single controls: every counterexample of tests.repro_audit9 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict (both modes, the recorder
of a retirement, the order of the records). Each stage of the round adds its section."""
import copy
import json
import pathlib
import unittest

from refeval import evaluate

from . import repro_audit9 as r9
from .controls_p1b1 import entry_of, resolve
from .fixtures import Case, base_fact


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


class A146Counterexamples(unittest.TestCase):
    def test_every_counterexample_and_control_of_a146_is_as_expected(self):
        rows = r9.run_all()
        a146 = [r for r in rows if r["id"] == "A-146"]
        self.assertEqual(len(a146), 120)
        self.assertEqual([r["label"] for r in a146 if r["established"]], [])
        self.assertEqual([r["label"] for r in a146 if r["rejected"] or r["submission"] == "builder_error"], [])


class A146Retirement(unittest.TestCase):
    def test_the_recorder_and_the_mode_do_not_change_what_a_retirement_can_remove(self):
        for sel in ("only_result", "none", "best_of_runs"):
            for reason in r9.REASONS:
                seen = {result(r9.retire_case(m, sel, reason, by)) for m in r9.MODES for by in ("P-author", "P-rev")}
                self.assertEqual(len({s[0] for s in seen}), 1, (sel, reason, seen))
                self.assertNotEqual(next(iter(seen))[0], "ready", (sel, reason))

    def test_a_retirement_of_a_distinct_run_leaves_the_conflict_and_a_true_duplicate_does_not(self):
        distinct = result(r9.retire_case("self_confirmed", "only_result", "data_entry_error", "P-rev"))
        self.assertEqual(distinct[0], "blocked")
        self.assertIn("numeric_selection_conflict", distinct[1])
        self.assertEqual(result(r9.retire_case("self_confirmed", "only_result", "data_entry_error", "P-rev", f2="same")), ("ready", ()))

    def test_a_same_observation_with_an_incompatible_value_is_no_duplicate_whatever_the_reason(self):
        """Second ruling: the retired record must be the same observation AND compatible. 61.00 against 74.84 for one run stays and is reported;
        the same value, or a rounded value of the other record, is a duplicate; another count (n_eval) is a contradiction."""
        for mode in r9.MODES:
            for reason in r9.REASONS:
                for by in ("P-author", "P-rev"):
                    state, codes = result(r9.retire_case(mode, "only_result", reason, by, f2="conflicting"))
                    self.assertEqual((state, "numeric_fact_contradiction" in codes), ("blocked", True), (mode, reason, by))
                    self.assertEqual(result(r9.retire_case(mode, "only_result", reason, by, f2="same")), ("ready", ()), (mode, reason, by))

    def test_a_same_observation_with_a_rounded_value_of_the_live_record_is_a_duplicate_and_another_count_is_not(self):
        for mode, value, n_eval, expected in (("self_confirmed", "74.8", None, "ready"), ("independent", "74.8", None, "ready"),
                                              ("self_confirmed", "74.84", 500, "blocked"), ("independent", "74.84", 500, "blocked")):
            c = Case(mode)
            c.reset_fact(run=r9.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=r9.EXACT("74.84"))
            over = dict(n_eval=n_eval) if n_eval else {}
            vo = r9.ROUND(value) if value == "74.8" else r9.EXACT(value)
            r9.second(c, "E2", "F2", run_id="RUN-1", seed=1, run=r9.run("G", 1, "RUN-1"), value=value, value_object=vo, **over)
            r9.say(c, "74.84", 2, selection="only_result")
            resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, expected, (mode, value, n_eval, codes))
            if expected == "blocked":
                self.assertIn("numeric_fact_contradiction", codes)

    def test_a_retirement_of_a_record_of_unknown_identity_confirms_no_duplicate(self):
        for mode in r9.MODES:
            c = Case(mode)
            c.reset_fact(run=r9.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=r9.EXACT("74.84"))
            r9.second(c, "E2", "F2", run_id="RUN-2", seed=None, run=r9.run("G", None, "RUN-2"), value="74.84", value_object=r9.EXACT("74.84"))
            r9.say(c, "74.84", 2, selection="only_result")
            resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, "draft_only")
            self.assertIn("numeric_selection_undisclosed", codes)

    def test_two_records_retired_as_duplicates_of_each_other_confirm_nothing(self):
        for mode in r9.MODES:
            c = Case(mode)
            c.reset_fact(run=r9.run("G", 1, "RUN-1"), run_id="RUN-1", seed=1, value_object=r9.EXACT("74.84"))
            r9.second(c, "E2", "F2", run_id="RUN-2", seed=2, run=r9.run("G", 2, "RUN-2"), value="90.00", value_object=r9.EXACT("90.00"))
            r9.second(c, "E3", "F3", cite=False, run_id="RUN-2", seed=2, run=r9.run("G", 2, "RUN-2"), value="90.00", value_object=r9.EXACT("90.00"))
            r9.say(c, "74.84", 2, selection="only_result")
            resolve(c, "RES-1", "retired", entry_of(c, "E2", "F2"), reason="duplicate_registration")
            resolve(c, "RES-2", "retired", entry_of(c, "E3", "F3"), reason="duplicate_registration")
            state, codes = result(c.standard_approvals().finish())
            self.assertEqual(state, "blocked")
            self.assertIn("numeric_selection_conflict", codes)

    def test_the_order_of_the_elements_does_not_change_the_verdict(self):
        for reason in ("duplicate_registration", "data_entry_error"):
            for f2 in ("distinct", "same"):
                data = r9.retire_case("self_confirmed", "only_result", reason, "P-rev", f2=f2)
                flipped = copy.deepcopy(data)
                flipped["elements"] = flipped["elements"][::-1]
                self.assertEqual(result(data), result(flipped))


class A146Literature(unittest.TestCase):
    def test_only_a_withdrawal_by_the_source_removes_another_literature_study(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-146S"]
        self.assertEqual(len(rows), 10)
        self.assertEqual([r["label"] for r in rows if r["established"] or r["rejected"] or r["submission"] == "builder_error"], [])
        for mode in r9.MODES:
            for sel in ("only_result", "preselected_run"):
                self.assertNotIn("numeric_competing_candidate", result(r9.lit_retired(mode, "withdrawn_by_source", sel))[1], (mode, sel))
                for reason in ("protocol_change", "relevance_changed", "data_entry_error", "duplicate_registration"):
                    self.assertIn("numeric_competing_candidate", result(r9.lit_retired(mode, reason, sel))[1], (mode, sel, reason))


class A142Counterexamples(unittest.TestCase):
    def test_every_counterexample_and_control_of_a142_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-142"]
        self.assertEqual(len(rows), 50)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


class A142Relations(unittest.TestCase):
    """The relation between two other observations (distinct, with values that cannot be one) does not depend on which record is bound."""

    def test_the_verdict_does_not_depend_on_the_bound_record_the_citation_or_the_order(self):
        for mode in r9.MODES:
            for sel in ("none", "preselected_run"):
                for bound in (1, 2, 3):
                    seen = {result(r9.build142(mode, bound, sel, cite=cite, reverse=rev))[0]
                            for cite in ("all", "bound") for rev in (False, True)}
                    self.assertNotIn("ready", seen, (mode, sel, bound))
                    self.assertEqual(len(seen), 1, (mode, sel, bound, seen))

    def test_unknown_identity_neither_merges_nor_hides_a_conflict(self):
        state, codes = result(r9.build142("self_confirmed", 1))
        self.assertEqual(state, "draft_only")
        self.assertIn("numeric_selection_undisclosed", codes)
        # the same three records with E2 and E3 on one value: nothing to hold
        self.assertEqual(result(r9.build142("self_confirmed", 1, ns=(None, 155, 155))), ("ready", ()))

    def test_the_position_of_the_unknown_seed_and_the_number_of_observations_do_not_matter(self):
        for pos in (1, 2, 3):
            seeds = tuple(None if i + 1 == pos else i + 1 for i in range(3))
            self.assertNotEqual(result(r9.build142("self_confirmed", pos, seeds=seeds))[0], "ready", pos)
        for extra in (((155, 4),), ((155, 4), (20000, 5)), ((155, None),)):
            self.assertNotEqual(result(r9.build142("self_confirmed", 1, extra=extra))[0], "ready", extra)

    def test_a_disclosed_group_is_not_a_conflict_but_a_conflict_outside_it_is(self):
        kw = dict(seeds=(1, 2, 3), run_ids=("RUN-1", "RUN-1", "RUN-3"), groups=("G", "H", "H"), extra=((None, 4, "60.00"),), k=2)
        self.assertEqual(result(r9.build142("self_confirmed", 1, "best_of_runs", ns=(None, 155, 155), **kw))[0], "ready")
        self.assertNotEqual(result(r9.build142("self_confirmed", 1, "best_of_runs", **kw))[0], "ready")


class A145Counterexamples(unittest.TestCase):
    def test_every_counterexample_and_control_of_a145_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-145"]
        self.assertEqual(len(rows), 52)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


class A145Joint(unittest.TestCase):
    def test_whichever_record_is_bound_the_hidden_condition_is_reported(self):
        for mode in r9.MODES:
            for hidden in r9.HIDDEN:
                for bound in (1, 2, 3):
                    state, codes = result(r9.build145(mode, bound, hidden=hidden))
                    self.assertEqual(state, "draft_only", (mode, hidden, bound))
                    self.assertIn("numeric_condition_unreviewed", codes)

    def test_a_common_value_or_a_named_condition_keeps_the_claim_ready(self):
        for hidden in r9.HIDDEN:
            self.assertEqual(result(r9.build145("self_confirmed", 1, e3="49.9", hidden=hidden)), ("ready", ()))
            self.assertEqual(result(r9.build145("independent", 1, hidden=hidden, qualified=True)), ("ready", ()))

    def test_the_order_of_the_elements_does_not_change_the_verdict(self):
        self.assertEqual(result(r9.build145("self_confirmed", 1)), result(r9.build145("self_confirmed", 1, reverse=True)))


class A143A144Counterexamples(unittest.TestCase):
    def test_every_counterexample_and_control_of_a143_and_a144_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] in ("A-143", "A-144")]
        self.assertEqual(len(rows), 92)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


class A143Aggregates(unittest.TestCase):
    def test_the_verdict_does_not_depend_on_the_bound_record_the_citations_the_order_or_the_ids(self):
        for agg, g, gv in r9.IMPOSSIBLE:
            for mode in r9.MODES:
                seen = {result(r9.build143(mode, agg, g, gv, **kw)) for kw in (dict(), dict(cite=False), dict(reverse=True), dict(ids=20), dict(hexact=True))}
                self.assertEqual(seen, {("blocked", ("numeric_selection_conflict",))}, (agg, mode))
                state, codes = result(r9.build143(mode, agg, g, gv, bound="H"))          # the bound aggregate: the same reason among others
                self.assertEqual(state, "blocked")
                self.assertIn("numeric_selection_conflict", codes)

    def test_a_consistent_aggregate_and_missing_or_undetermined_constituents_are_no_contradiction(self):
        for agg, g, gv in r9.IMPOSSIBLE:
            self.assertEqual(result(r9.build143("self_confirmed", agg, g, gv, h=("50.0", "50.0"))), ("ready", ()), agg)
            self.assertNotIn("numeric_selection_conflict", result(r9.build143("independent", agg, g, gv, drop_h=True))[1], agg)

    def test_the_exact_extreme_of_another_group_is_compared(self):
        for agg, g, gv, h in (("max", ("20.0", "50.0"), "50.0", ("49.9", "50.1")), ("min", ("50.0", "80.0"), "50.0", ("49.9", "50.1"))):
            state, codes = result(r9.build143("self_confirmed", agg, g, gv, h=h))
            self.assertEqual(state, "draft_only", agg)
            self.assertIn("numeric_competing_candidate", codes)
            self.assertNotIn("numeric_selection_conflict", codes)
            self.assertNotEqual(result(r9.build143("self_confirmed", agg, g, gv, h=h, bound="H"))[0], "ready", agg)
        self.assertEqual(result(r9.build143("self_confirmed", "max", ("20.0", "50.0"), "50.0", h=("49.9", "50.0"))), ("ready", ()))
        self.assertEqual(result(r9.build143("self_confirmed", "min", ("50.0", "80.0"), "50.0", h=("50.0", "50.1"))), ("ready", ()))


class A147MismatchedRoleAndMethod(unittest.TestCase):
    def test_every_counterexample_and_control_of_a147_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-147"]
        self.assertEqual(len(rows), 110)
        self.assertEqual([r["label"] for r in rows if r["established"] or r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_bound_fact_of_another_role_gives_a_concrete_reason_and_keeps_the_independent_checks(self):
        for mode in r9.MODES:
            for kw in (dict(bound_role="mean", selection="best_of_runs", k=3, runs=3), dict(bound_role="single", selection="group_statistic", slot_agg="mean", k=2, runs=2),
                       dict(bound_role="single", group=None, selection="group_statistic", slot_agg="mean", k=2, runs=2)):
                r = evaluate(r9.build147(mode, **kw))
                self.assertNotIn("evaluator_error", r["reason_codes"], kw)
                self.assertIn("numeric_context_mismatch", r["reason_codes"], kw)
                status = r["claims"]["CL1"]["check_status"]
                self.assertEqual((status["source"], status["value"], status["context"]), ("pass", "pass", "fail"), kw)
                self.assertNotEqual(status["selection"], "pass", kw)

    def test_every_sentence_of_the_template_against_every_role_is_never_an_evaluator_error(self):
        for mode in r9.MODES:
            for role in ("single", "mean", "median", "max", "min"):
                for group in ("G", None):
                    if role != "single" and group is None:
                        continue
                    for sel, agg, k in (("none", "single", None), ("only_result", "single", None), ("preselected_run", "single", None),
                                        ("best_of_runs", "single", 2)) + tuple(("group_statistic", a, 2) for a in ("mean", "median", "max", "min")):
                        codes = evaluate(r9.build147(mode, role, group, sel, agg, k, 2))["reason_codes"]
                        self.assertNotIn("evaluator_error", codes, (mode, role, group, sel, agg))

    def test_normal_single_and_aggregate_reports_stay_ready(self):
        for mode in r9.MODES:
            for sel, k, n in (("none", None, 1), ("only_result", None, 1), ("preselected_run", None, 1), ("best_of_runs", 3, 3)):
                self.assertEqual(result(r9.build147(mode, "single", "G", sel, "single", k, n)), ("ready", ()), (mode, sel))

    def test_an_unknown_internal_fault_still_stops_as_evaluator_error(self):
        from refeval import evidence
        original = evidence.check_competition
        try:
            def broken(*a, **kw):
                raise RuntimeError("internal")
            evidence.check_competition = broken
            r = evaluate(r9.build147("self_confirmed", "single", "G", "none", "single", None, 1))
        finally:
            evidence.check_competition = original
        self.assertEqual((r["submission"], r["reason_codes"]), ("blocked", ["evaluator_error"]))


class A148FactOrder(unittest.TestCase):
    def test_every_counterexample_and_control_of_a148_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-148"]
        self.assertEqual(len(rows), 102)
        self.assertEqual([r["label"] for r in rows if r["established"] or r["rejected"] or r["submission"] == "builder_error"], [])

    def test_all_orders_of_the_facts_give_the_same_reasons_and_refs(self):
        from itertools import permutations
        for mode in r9.MODES:
            for kw in (dict(bound="F1"), dict(bound="A1"), dict(bound="A2"), dict(bound="AG", agg=True), dict(bound="F1", a2="74.8", f1="80.0"),
                       dict(bound="F1", a2="74.8")):
                views = {repr(r9.view148(evaluate(r9.build148(mode, o, **kw)))) for o in permutations(("A1", "A2", "F1"))}
                self.assertEqual(len(views), 1, (mode, kw))

    def test_splitting_the_records_and_renaming_ids_change_no_code_detail_or_check_state(self):
        for mode in r9.MODES:
            for kw in (dict(bound="F1"), dict(bound="A2"), dict(bound="AG", agg=True)):
                ref = r9.view148(evaluate(r9.build148(mode, **kw)), False)
                self.assertEqual(r9.view148(evaluate(r9.build148(mode, rename=True, **kw)), False), ref, (mode, kw))
                for o in (("F1", "A2", "A1"), ("A2", "F1", "A1")):
                    self.assertEqual(r9.view148(evaluate(r9.build148(mode, o, split=True, **kw)), False), ref, (mode, kw, o))

    def test_a_contradictory_run_has_no_rank_but_keeps_the_contradiction(self):
        for mode in r9.MODES:
            r = evaluate(r9.build148(mode))
            self.assertEqual(r["submission"], "blocked")
            self.assertEqual(set(r["reason_codes"]), {"numeric_fact_contradiction", "numeric_selection_undisclosed"})

    def test_a_real_conflict_without_a_contradiction_is_kept(self):
        r = evaluate(r9.build148("self_confirmed", a2="74.8"))
        self.assertEqual(r["reason_codes"], ["numeric_selection_conflict"])


class A149LiteratureCheck(unittest.TestCase):
    def test_every_case_of_a149_is_as_expected(self):
        rows = [r for r in r9.run_all() if r["id"] == "A-149"]
        self.assertEqual(len(rows), 30)
        self.assertEqual([r["label"] for r in rows if r["established"] or r["rejected"] or r["submission"] == "builder_error"], [])

    def test_a_checked_role_report_is_ready_and_is_not_promoted(self):
        for mode in r9.MODES:
            for kind in ("secondary_citation", "author_summary", "figure_reading"):
                self.assertEqual(result(r9.lit149(mode, kind)), ("ready", ()), (mode, kind))
                self.assertIn("numeric_source_mode_mismatch", result(r9.lit149(mode, kind, role="original_report"))[1], (mode, kind))

    def test_the_unused_constant_is_gone(self):
        from refeval import facts
        self.assertFalse(hasattr(facts, "UNVERIFIED_KINDS"))


HERE = pathlib.Path(__file__).resolve().parent
DROP = ("approvals", "signatures", "impact_judgements", "revocation_history")


def science(data):
    """The scientific input and the register: everything except approvals, signatures, impact judgements and the revocation history."""
    return {k: v for k, v in data.items() if k not in DROP}


class EarlierApprovals(unittest.TestCase):
    """legacy7: inputs built and approved on the audited commit 032f9f0 (p1b-1.7, ref-numeric-6), passed unchanged to the corrected evaluator."""

    def rows(self):
        return json.loads((HERE / "legacy7" / "frozen_032f9f0_audit9.json").read_text(encoding="utf-8"))

    def test_the_old_approvals_give_no_ready_under_the_new_rules(self):
        """80 inputs: 48 counterexamples that 032f9f0 judged ready (A-142 10, A-143 10, A-144 8, A-145 10, A-146 10) and 32 normal inputs it judged ready."""
        rows = self.rows()
        self.assertEqual((len(rows), sum(r["counterexample"] for r in rows)), (80, 48))
        self.assertEqual({r["verdict_then"] for r in rows}, {"ready"})
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator(self):
        from refeval import vocab
        from refeval.canon import rules_digest
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-6", "p1b-1.7")
        self.assertNotEqual(now, old)
        self.assertEqual((vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION), ("ref-numeric-11", "p1b-1.12"))
        for row in self.rows():
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_three_levels_of_identity_between_the_old_and_the_new_tree(self):
        """Same generator twice: identical. The scientific input and the register frozen at 032f9f0 against the one built now: identical.
        The complete input with approvals: never identical (the approvals bind the rules version of their evaluator)."""
        cases = {lab: fn for _i, lab, fn, _e in r9.CASES}
        rows = self.rows()
        self.assertEqual(sum(cases[r["name"]]() == cases[r["name"]]() for r in rows), 80)
        self.assertEqual(sum(science(cases[r["name"]]()) == science(r["input"]) for r in rows), 80)
        self.assertEqual(sum(cases[r["name"]]() == r["input"] for r in rows), 0)

    def test_rebuilt_with_new_approvals_the_counterexamples_do_not_stand_and_the_normal_inputs_are_ready(self):
        rows = {r["label"]: r for r in r9.run_all()}
        for row in self.rows():
            now = rows[row["name"]]
            self.assertFalse(now["established"], row["name"])
            if not row["counterexample"]:
                self.assertEqual(now["submission"], "ready", row["name"])


if __name__ == "__main__":
    unittest.main()
