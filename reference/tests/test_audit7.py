"""Tests of the seventh independent audit (A-138 .. A-141) that are not single controls: every counterexample (and the normal controls that must
stay ready, so that nothing passes by holding everything); properties over the transformations that must not change a verdict (both modes,
the record that the claim is bound to, citation on and off, the order of the records, the ids and seeds, swapped sides); the earlier
approvals (legacy6: inputs frozen at the audited commit e2859f0 with the approvals made then) are not accepted as satisfying the new rules."""
import copy
import itertools
import json
import pathlib
import unittest
from fractions import Fraction

from refeval import evaluate, vocab

from . import repro_audit8 as r8
from .test_audit6 import with_more_records

HERE = pathlib.Path(__file__).resolve().parent


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


def reversed_elements(data):
    out = copy.deepcopy(data)
    out["elements"] = out["elements"][::-1]
    return out


class Counterexamples(unittest.TestCase):
    def test_every_counterexample_of_the_seventh_audit_is_refused_or_as_expected(self):
        rows = r8.run_all()
        self.assertEqual(len(rows), 184)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])
        by = {}
        for r in rows:
            by[r["id"]] = by.get(r["id"], 0) + 1
        self.assertEqual(by, {"A-138": 24, "A-139": 64, "A-140": 58, "A-141": 38})

    def test_the_normal_controls_are_ready_and_the_counterexamples_are_not_so_that_nothing_passes_by_holding_everything(self):
        rows = r8.run_all()
        for ident in ("A-138", "A-139", "A-140", "A-141"):
            mine = [r for r in rows if r["id"] == ident]
            self.assertTrue(any(r["submission"] == "ready" for r in mine), ident)
            self.assertTrue(any(r["submission"] != "ready" for r in mine), ident)
        self.assertGreaterEqual(sum(1 for r in rows if r["submission"] == "ready"), 40)


class ProtocolIsPartOfTheObservation(unittest.TestCase):
    """A-141: a run id and seed under another protocol are another observation; unchanged under every transformation."""
    GRID = list(itertools.product(("P1", "P2"), ("RUN-1", "RUN-2"), (1, 2, None)))

    def expected(self, run_id, seed, protocol):
        if (run_id, seed, protocol) == ("RUN-1", 1, "P1"):
            return "ready"
        if protocol == "P2" or (run_id == "RUN-2" and seed == 2):
            return "blocked"
        return "draft_only"

    def test_the_24_conditions_in_both_modes_and_with_the_sides_swapped_or_the_records_in_the_other_order(self):
        first = ("RUN-1", 1, "P1")
        for mode, (protocol, run_id, seed) in itertools.product(r8.MODES, self.GRID):
            second = (run_id, seed, protocol)
            data = r8.two_records(mode, first, second)
            base = result(data)
            self.assertEqual(base[0], self.expected(run_id, seed, protocol), (mode, second))
            self.assertEqual(result(r8.two_records(mode, second, first)), base, ("swapped", mode, second))
            self.assertEqual(result(reversed_elements(data)), base, ("reversed", mode, second))

    def test_another_protocol_is_distinct_whatever_the_run_id_and_the_seeds(self):
        for mode, (run_id, seed, first_seed) in itertools.product(r8.MODES, itertools.product(("RUN-1", "RUN-2"), (1, 2, None), (1, 2, None))):
            got = result(r8.two_records(mode, ("RUN-1", first_seed, "P1"), (run_id, seed, "P2")))
            self.assertEqual(got, ("blocked", ("numeric_selection_conflict",)), (mode, run_id, seed, first_seed))

    def test_the_names_of_the_protocols_do_not_matter_only_whether_they_differ(self):
        for mode, (a, b) in itertools.product(r8.MODES, (("P1", "P2"), ("PROT-A", "PROT-B"), ("Z", "A"))):
            self.assertEqual(result(r8.two_records(mode, ("RUN-1", 1, a), ("RUN-1", 1, b)))[0], "blocked", (mode, a, b))
            self.assertEqual(result(r8.two_records(mode, ("RUN-1", 1, a), ("RUN-1", 1, a))), ("ready", ()), (mode, a))


class MeanOfRoundedRunsNearTheEnd(unittest.TestCase):
    """A-138: a mean of runs whose rounded values give 0 % or 100 % at most, shown as 0 or 100, is misrepresented; the same value exactly is not."""

    def test_both_modes_every_size_and_the_order_of_the_runs(self):
        for mode, n in itertools.product(r8.MODES, (1000, 10000, 100000)):
            for parts, shown, want in ((("0.1", "0.3"), "0", "blocked"), (("99.9", "99.7"), "100", "blocked"),
                                       (("0.0", "0.0"), "0", "ready"), (("100.0", "100.0"), "100", "ready")):
                states = {result(r8.mean_display(mode, p, shown, n)) for p in (parts, parts[::-1])}
                self.assertEqual(len(states), 1, (mode, n, parts))
                self.assertEqual(next(iter(states))[0], want, (mode, n, parts))
                self.assertEqual(result(reversed_elements(r8.mean_display(mode, parts, shown, n))), next(iter(states)))

    def test_extra_approvals_signatures_and_no_impact_judgements_do_not_lift_the_stop(self):
        for mode in r8.MODES:
            data = r8.mean_display(mode, ("0.1", "0.3"), "0", 1000)
            self.assertIn("numeric_boundary_misrepresented", evaluate(with_more_records(data))["reason_codes"])
            self.assertNotEqual(evaluate(with_more_records(data))["submission"], "ready")


class MeanAgainstAnotherAggregate(unittest.TestCase):
    """A-139: the range and the lattice of a mean; unchanged by the side the claim is bound to, the order of the records and the run ids."""

    def test_the_four_variations_of_a_case_give_one_verdict(self):
        for mode, (runs, shown, places, n, hs) in itertools.product(r8.MODES, r8.A139):
            for h, want in hs:
                verdicts = {
                    result(r8.two_means(mode, runs, shown, places, n, h)),
                    result(r8.two_means(mode, runs, shown, places, n, h, h_runs=r8.halves(h))),
                    result(r8.two_means(mode, runs, shown, places, n, h, h_runs=r8.halves(h), h_first=True, reorder=True)),
                    result(r8.two_means(mode, runs, shown, places, n, h, h_runs=r8.halves(h), bound="H")),
                }
                self.assertEqual(len(verdicts), 1, (mode, n, h, verdicts))
                self.assertEqual(next(iter(verdicts))[0], "ready" if want == "ready" else "draft_only", (mode, n, h))


class ThreeObservations(unittest.TestCase):
    """A-140: E1 rounded 50 hides E2 and E3 whichever record the claim is bound to; the order, the ids, the citation and the selection do not
    change it; two records that are the same value keep it ready."""

    def test_held_for_every_binding_order_id_citation_and_swap(self):
        for mode, bind, reverse, ids, cite, pair in itertools.product(r8.MODES, (1, 2, 3), (False, True), (False, True), (True, False),
                                                                     (("49.9", "50.1"), ("50.1", "49.9"))):
            got = result(r8.three(mode, *pair, bind=bind, cite=cite, reverse=reverse, ids=ids))
            self.assertEqual(got, ("draft_only", ("numeric_selection_undisclosed",)), (mode, bind, reverse, ids, cite, pair))

    def test_two_equal_values_are_ready_whichever_record_is_bound(self):
        for mode, bind, reverse, ids, cite, value in itertools.product(r8.MODES, (1, 2, 3), (False, True), (False, True), (True, False), ("50.0", "49.9")):
            self.assertEqual(result(r8.three(mode, value, value, bind=bind, cite=cite, reverse=reverse, ids=ids)), ("ready", ()),
                             (mode, bind, reverse, ids, cite, value))

    def test_a_disclosed_selection_keeps_the_hold(self):
        for mode, bind in itertools.product(r8.MODES, (1, 2, 3)):
            self.assertEqual(result(r8.three(mode, "49.9", "50.1", bind=bind, selection="preselected_run"))[0], "draft_only")
            self.assertEqual(result(r8.three(mode, "50.0", "50.0", bind=bind, selection="preselected_run")), ("ready", ()))

    def test_candidates_outside_the_group_must_agree_with_each_other(self):
        for mode in r8.MODES:
            self.assertEqual(result(r8.outside_group(mode, "49.9", "50.1")), ("draft_only", ("numeric_competing_candidate",)), mode)
            self.assertEqual(result(r8.outside_group(mode, "50.0", "50.0")), ("ready", ()), mode)
            self.assertEqual(result(r8.outside_group(mode, "50.1", "49.9")), ("draft_only", ("numeric_competing_candidate",)), mode)

    def test_extra_approvals_do_not_lift_the_hold(self):
        for mode in r8.MODES:
            more = with_more_records(r8.three(mode, "49.9", "50.1", 2))
            self.assertNotEqual(evaluate(more)["submission"], "ready")
            self.assertIn("numeric_selection_undisclosed", evaluate(more)["reason_codes"])


class EarlierApprovals(unittest.TestCase):
    """legacy6: inputs of the audited commit e2859f0 with the approvals made then, passed unchanged to the corrected evaluator."""

    def rows(self, name):
        return json.loads((HERE / "legacy6" / name).read_text(encoding="utf-8"))

    def test_inputs_approved_under_p1b_1_6_do_not_meet_the_new_rules_automatically(self):
        """Ten inputs of the sixth audit that e2859f0 judged ready, with the approvals made then."""
        rows = self.rows("frozen_e2859f0.json")
        self.assertEqual(len(rows), 10)
        for row in rows:
            r = evaluate(row["input"])
            self.assertEqual(row["verdict_then"], "ready")
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_inputs_of_the_seventh_audit_frozen_at_the_old_tree_keep_none_of_their_approvals(self):
        """64 inputs built and approved on e2859f0 (48 counterexamples that it judged wrongly, 16 normal controls it judged ready)."""
        rows = self.rows("frozen_e2859f0_audit8.json")
        self.assertEqual(len(rows), 64)
        self.assertEqual(sum(r["counterexample"] for r in rows), 48)
        self.assertEqual({r["id"]: sum(1 for x in rows if x["id"] == r["id"] and x["counterexample"]) for r in rows},
                         {"A-138": 8, "A-139": 16, "A-140": 14, "A-141": 10})
        old_digest = {a["rules_version"] for r in rows for a in r["input"]["approvals"]}
        self.assertEqual(len(old_digest), 1)
        for row in rows:
            r = evaluate(row["input"])
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_old_approvals_carry_the_rules_of_the_old_evaluator_not_the_new_one(self):
        from refeval.canon import rules_digest
        rows = self.rows("frozen_e2859f0_audit8.json") + self.rows("frozen_e2859f0.json")
        now = rules_digest("ref-rules-2", vocab.NUMERIC_RULES_VERSION, vocab.EVALUATOR_VERSION)
        old = rules_digest("ref-rules-2", "ref-numeric-5", "p1b-1.6")
        self.assertNotEqual(now, old)
        for row in rows:
            self.assertEqual({a["rules_version"] for a in row["input"]["approvals"]} & {now}, set(), row["name"])

    def test_the_same_inputs_with_approvals_made_now_are_judged_by_the_new_rules(self):
        """Rebuilt with fresh approvals: the counterexamples are what the finding requires, the normal controls are ready again."""
        rows = r8.run_all()
        frozen = {r["name"]: r for r in self.rows("frozen_e2859f0_audit8.json")}
        for row in rows:
            if row["label"] in frozen:
                if frozen[row["label"]]["counterexample"]:
                    self.assertFalse(row["established"], row["label"])
                else:
                    self.assertEqual(row["submission"], "ready", row["label"])
        self.assertEqual([r["label"] for r in rows if r["established"]], [])


class MutationRound(unittest.TestCase):
    """Hand-written expectations for the places that the mutation round of the seventh audit found unguarded: the pieces of the common
    value of a set (facts.can_all_equal) and of the lattice of a mean (evidence.mean_lattice, aggregate_feasible)."""

    @staticmethod
    def acc(shown, n, rule="nearest_even"):
        from refeval import facts
        from .test_common_oracle import accuracy_fact
        return facts.feasible([accuracy_fact(("rounded", shown, rule, n))])

    @staticmethod
    def prec(shown, n):
        from refeval import facts
        from .test_common_oracle import precision_fact
        return facts.feasible([precision_fact(("rounded", shown, "nearest_even", n))])

    def test_three_lattices_meet_only_on_multiples_of_one_over_the_gcd_of_all(self):
        from refeval import facts
        # 29 % shown: over 300 and 600 items a multiple of 1/100 (0.29) is possible, over 7 items only 2/7: no value is common to the three
        a, b, c = self.acc("29", 300), self.acc("29", 600), self.acc("29", 7)
        self.assertTrue(facts.can_all_equal([a, b]))
        self.assertIs(facts.can_all_equal([a, b, c]), False)
        # 28.7 %: 86/300 = 172/600 is no multiple of 1/100, so the third lattice (1/10000, 28.66 .. 28.74 %) cannot hold it with the two others
        d, e, f = self.acc("28.7", 300), self.acc("28.7", 600), self.acc("28.7", 10000)
        self.assertTrue(facts.can_all_equal([d, e]))
        self.assertIs(facts.can_all_equal([d, e, f]), False)

    def test_a_set_whose_first_and_last_meet_but_not_the_middle_has_no_common_value(self):
        from refeval import facts
        self.assertIs(facts.can_all_equal([self.acc("50", None), self.acc("60", None), self.acc("50", None)]), False)

    def test_ratios_meet_where_the_smallest_denominator_is_within_the_smallest_bound(self):
        from refeval import facts
        # 50.25 % needs a denominator of 197 or more (100/199): possible with 1000 items, not with the 150 of the other observation
        self.assertIs(facts.can_all_equal([self.prec("50", 150), self.prec("50.25", 1000)]), False)

    def test_a_lattice_and_ratios_meet_within_the_smallest_denominator_bound(self):
        from refeval import facts
        # 154/300 = 77/150 (51.3 %): a ratio of denominator up to 200 can be it, one of denominator up to 100 cannot; both are needed
        lat = self.acc("51.3", 300)
        self.assertTrue(facts.can_all_equal([lat, self.prec("51", 200)]))
        self.assertIs(facts.can_all_equal([lat, self.prec("51", 100)]), False)
        self.assertIs(facts.can_all_equal([lat, self.prec("51", 100), self.prec("51", 200)]), False)

    def test_an_empty_observation_takes_no_part_in_the_common_value(self):
        from refeval import facts
        empty = facts.Feasible(empty=True, why="no value satisfies every record")
        self.assertIs(facts.can_all_equal([self.acc("50", None), self.acc("60", None), empty]), False)
        self.assertIs(facts.can_all_equal([self.acc("50", None), empty]), True)

    def test_a_common_value_that_is_not_decided_is_a_hold_not_a_pass(self):
        from refeval import evidence, facts
        # a lattice of 10^8 items (1,000,000 possible counts) and a ratio of any denominator up to 300,000: neither proven nor refuted
        a, b = self.acc("50", 10 ** 8), self.prec("50", 300000)
        self.assertIsNone(facts.can_all_equal([a, b]))
        from .test_common_oracle import accuracy_fact, precision_fact
        fa, fb = accuracy_fact(("rounded", "50", "nearest_even", 10 ** 8)), precision_fact(("rounded", "50", "nearest_even", 300000))
        self.assertTrue(evidence.jointly_differ(fa, [fb]), "not decided: the pair is held")
        self.assertFalse(evidence.jointly_differ(fa, [accuracy_fact(("rounded", "50", "nearest_even", 1000))]))

    def test_the_lattice_of_a_mean_is_the_sums_of_the_runs_over_one_number_of_items(self):
        from refeval import evidence, facts
        from .test_mean_oracle import ROUNDED, RUN, fact
        runs = [fact("R1", "G", "single", RUN("G", 1), ROUNDED("30", "nearest_even"), n_eval=1000),
                fact("R2", "G", "single", RUN("G", 2), ROUNDED("50", "nearest_even"), n_eval=1000)]
        fes = [facts.feasible([r]) for r in runs]
        self.assertEqual([f.ks for f in fes], [(295, 305), (495, 505)])
        self.assertEqual(evidence.mean_lattice("mean", fes), (2000, 790, 810))
        self.assertIsNone(evidence.mean_lattice("median", fes))
        self.assertIsNone(evidence.mean_lattice("mean", [fes[0], self.acc("50", 500)]), "another number of items: no common lattice")
        self.assertIsNone(evidence.mean_lattice("mean", [fes[0], self.prec("50", 30)]), "a run without a lattice")
        self.assertIsNone(evidence.mean_lattice("mean", []))

    def test_the_reported_constraint_cuts_the_sums_and_a_disjoint_one_falls_back(self):
        from refeval import evidence, facts
        from .test_mean_oracle import AGG, ROUNDED, RUN, fact
        runs = [fact("R1", "G", "single", RUN("G", 1), ROUNDED("30", "nearest_even"), n_eval=1000),
                fact("R2", "G", "single", RUN("G", 2), ROUNDED("50", "nearest_even"), n_eval=1000)]
        for shown, rule, ks in (("40", "nearest_even", (790, 810)), ("39", "truncate", (790, 799)), ("40", "truncate", (800, 810))):
            agg = fact("A", "G", "mean", AGG("G", 2, "RUN-G"), ROUNDED(shown, rule))
            base = facts.feasible([agg])
            got = evidence.aggregate_feasible(base, [agg], runs + [agg])
            self.assertEqual((got.den, got.ks), (2000, ks), (shown, rule))
        agg = fact("A", "G", "mean", AGG("G", 2, "RUN-G"), ROUNDED("90", "nearest_even"))
        base = facts.feasible([agg])
        self.assertIs(evidence.aggregate_feasible(base, [agg], runs + [agg]), base, "a reported mean the runs cannot give is not narrowed")


class AggregateRecordKeepsNoLatticeOfItsOwn(unittest.TestCase):
    """Review follow-up 1: the lattice branch of `aggregate_feasible` takes only the interval and the items of the reported aggregate. That
    drops nothing, because `facts.feasible` gives a lattice (`den`, `ks`) or a `ratio_n` only to single runs, never to a mean or a median."""

    def test_a_reported_mean_or_median_has_no_lattice_no_ratio_and_no_listed_values_beyond_its_interval(self):
        from refeval import facts
        from .fixtures import base_fact
        from .test_mean_oracle import AGG, EXACT, ROUNDED
        for aggregation in ("mean", "median"):
            for metric, variant, counts in (("accuracy", "standard", None), ("accuracy", "standard", dict(numerator=50, denominator=100)),
                                            ("precision", "binary", None), ("precision", "binary", dict(numerator=5, denominator=10))):
                for vo in (ROUNDED("50", "nearest_even"), EXACT("50.0")):
                    f = facts.Fact(dict(id="E-A", kind="E", version=1),
                                   base_fact("A", aggregation=aggregation, metric=metric, metric_variant=variant, observed_counts=counts, n_eval=100,
                                             run=AGG("G", 2, "RUN-G"), run_id="RUN-G", seed=1, value_object=vo))
                    fe = facts.feasible([f])
                    label = (aggregation, metric, counts, vo["exactness"])
                    self.assertFalse(fe.empty, label)
                    self.assertIsNone(fe.den, label)
                    self.assertIsNone(fe.ks, label)
                    self.assertIsNone(fe.ratio_n, label)
                    self.assertFalse(fe.lattice, label)

    def test_what_the_reported_aggregate_does_carry_is_intersected(self):
        """The interval (and so a point value) is in the range of S, whatever else the record says."""
        from refeval import evidence, facts
        from .test_mean_oracle import AGG, EXACT, ROUNDED, RUN, fact
        runs = [fact("R1", "G", "single", RUN("G", 1), ROUNDED("20.0", "nearest_even"), n_eval=10000),
                fact("R2", "G", "single", RUN("G", 2), ROUNDED("80.0", "nearest_even"), n_eval=10000)]
        for n_eval in (None, 10, 100):
            agg = fact("A", "G", "mean", AGG("G", 2, "RUN-G"), EXACT("50.0"), n_eval=n_eval)
            got = evidence.aggregate_feasible(facts.feasible([agg]), [agg], runs + [agg])
            self.assertEqual((got.den, got.ks, got.point), (20000, (10000, 10000), Fraction(1, 2)), n_eval)
            self.assertEqual(got.values, (Fraction(1, 2),), n_eval)


class OnlyResultBranches(unittest.TestCase):
    """Review follow-ups 3 and 4: the self-experiment `only_result` decides by the run lower bound, the literature one adds the common-value test."""

    def test_self_experiment_a_second_distinct_run_blocks_even_when_the_values_can_be_one(self):
        for mode in r8.MODES:
            # the same exact value in both runs: a common true value exists, the second run is still a second run
            self.assertEqual(result(r8.two_records(mode, ("RUN-1", 1, "P1"), ("RUN-2", 2, "P1"))), ("blocked", ("numeric_selection_conflict",)), mode)
            self.assertEqual(result(r8.two_records(mode, ("RUN-1", 1, "P1"), ("RUN-1", 1, "P2"))), ("blocked", ("numeric_selection_conflict",)), mode)

    def test_literature_is_always_held_and_the_common_value_test_adds_one_competing_reason(self):
        from .controls_p1b1 import _lit_three
        for mode, selection in itertools.product(r8.MODES, ("only_result", "preselected_run")):
            self.assertEqual(result(_lit_three(mode, "49.9", "50.1", selection)),
                             ("draft_only", ("numeric_competing_candidate", "numeric_selection_undisclosed")), (mode, selection))
            self.assertEqual(result(_lit_three(mode, "50.0", "50.0", selection)), ("draft_only", ("numeric_selection_undisclosed",)), (mode, selection))


if __name__ == "__main__":
    unittest.main()
