"""Tests of the eighth independent audit (A-142 .. A-149) that are not single controls: every counterexample of tests.repro_audit9 and the
normal controls that must stay as they are, and properties over the transformations that must not change a verdict (both modes, the recorder
of a retirement, the order of the records). Each stage of the round adds its section."""
import copy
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


if __name__ == "__main__":
    unittest.main()
