"""Tests of the sixth independent audit (A-131 .. A-137) that are not single controls: every counterexample; the properties that the
bound record, the order of the records, the citation, a split of the records and extra approvals, signatures and no_impact judgements
never change a numeric stop (A-131 .. A-135); the diagnostic cap that must not decide the severity (A-136, counts 19/20/21/22, hold only,
block only, mixed, in every order); a question about a value that cannot be decided is held, never passed (A-131, A-133); the required
unknown check that keeps its own reason beside an independent one (A-137); the earlier approvals (legacy5)."""
import copy
import itertools
import json
import pathlib
import unittest
from unittest import mock

from refeval import evaluate, evidence, vocab
from refeval import facts as factlib
from refeval import numeric as nm

from . import repro_audit7 as r7
from .controls_p1b1 import EXACT, ROUND
from .fixtures import Case

HERE = pathlib.Path(__file__).resolve().parent
NUMERIC = {c for c, (_s, family, _r) in vocab.REASONS.items() if family in ("numeric", "evidence", "document")}
COMPARISON = set(vocab.CHECK_REASONS["competition"]) | set(vocab.CHECK_REASONS["selection"])


def codes(data, only=NUMERIC):
    return set(evaluate(data)["reason_codes"]) & only


def state(data):
    return evaluate(data)["submission"]


def with_more_records(data):
    """The same input with the approvals written again under other ids, signatures added, and no_impact judgements about other things: none of
    it may lift a numeric stop (the reasons of the base remain, and the state is not better)."""
    extra = copy.deepcopy(data)
    for a in list(extra["approvals"]):
        again = dict(copy.deepcopy(a), approval_id=a["approval_id"] + "-again")
        if a.get("signature_id"):
            again["signature_id"] = a["signature_id"] + "-again"
            sig = dict(copy.deepcopy(next(s for s in extra["signatures"] if s["signature_id"] == a["signature_id"])), signature_id=again["signature_id"])
            extra["signatures"].append(sig)
        extra["approvals"].append(again)
    extra["signatures"].append(dict(signature_id="SIG-unused", signer="P-rev", signed_digest="0" * 64, spec_version=2, verification="verified"))
    for a in list(extra["approvals"]):
        extra["impact_judgements"].append(dict(judgement_id="J-" + a["approval_id"], approval_id=a["approval_id"], element_id="E1", from_digest=None,
                                               to_digest=None, outcome="no_impact", judged_by="P-rev", level="independent", at=700))
    return extra


RANK = {"ready": 0, "draft_only": 1, "blocked": 2}


class Counterexamples(unittest.TestCase):
    def test_every_counterexample_of_the_sixth_audit_is_refused_or_as_expected(self):
        rows = r7.run_all()
        self.assertEqual(len(rows), 252)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])
        by = {}
        for ident, *_ in r7.CASES:
            by[ident] = by.get(ident, 0) + 1
        self.assertEqual(by, {"A-131": 80, "A-132": 64, "A-133": 20, "A-134": 16, "A-135": 24, "A-136": 32, "A-137": 16})

    def test_the_normal_controls_are_ready_so_that_nothing_passes_by_holding_everything(self):
        rows = r7.run_all()
        ready = [r for r in rows if r["submission"] == "ready"]
        for ident in ("A-131", "A-132", "A-133", "A-134", "A-135"):
            self.assertTrue(any(r["id"] == ident for r in ready), ident)
            self.assertTrue(any(r["id"] == ident and r["submission"] != "ready" for r in rows), ident)


class NothingLiftsASplitRatioStop(unittest.TestCase):
    """A-131: E1 rounded 50 over N items, E2 exact 50.0001 (no n_eval), the same observation; true value 500001/1000000."""

    def build(self, mode, n, bind=0, cite=True, reverse=False, metric="precision", variant="per_class"):
        data = r7.ratio_case(mode, metric, variant, (ROUND("50"), n, 1), [(EXACT("50.0001"), None, 1)], bind=bind, places=4 if bind else 0, cite=cite)
        if reverse:
            data["elements"] = data["elements"][::-1]
        return data

    def test_the_value_needs_the_reduced_denominator_whichever_record_is_bound_and_however_it_is_cited_or_ordered(self):
        for mode, metric, variant in itertools.product(r7.MODES, r7.METRICS, r7.VARIANTS):
            for n, want in ((200001, "blocked"), (999999, "blocked"), (1000000, "ready"), (1000001, "ready")):
                seen = set()
                for bind, cite, reverse in itertools.product((0, 1), (True, False), (False, True)):
                    data = self.build(mode, n, bind, cite, reverse, metric, variant)
                    seen.add((state(data), tuple(sorted(codes(data)))))
                    self.assertEqual(state(data), want, (mode, metric, variant, n, bind, cite, reverse))
                self.assertEqual(len(seen), 1, (mode, n, seen))

    def test_a_split_of_the_records_gives_the_state_of_the_single_record(self):
        for mode in r7.MODES:
            for n in (200001, 1000000):
                single = r7.ratio_case(mode, "precision", "per_class", (EXACT("50.0001"), n, 1), places=4)
                self.assertEqual(state(single), state(self.build(mode, n, 1)), (mode, n))

    def test_extra_approvals_signatures_and_no_impact_judgements_do_not_lift_the_stop(self):
        for mode in r7.MODES:
            for n in (200001, 200000):
                data = self.build(mode, n)
                base = codes(data)
                self.assertIn("numeric_fact_contradiction", base)
                more = with_more_records(data)
                self.assertNotEqual(state(more), "ready")
                self.assertTrue(base <= codes(more), (mode, n))

    def test_the_value_is_decided_by_the_reduced_denominator_not_by_a_search(self):
        """A single point is decided by its reduced denominator against the bound, however large (no search to 10^12)."""
        point = lambda p, q: nm.Interval(__import__("fractions").Fraction(p, q), True, __import__("fractions").Fraction(p, q), True)
        self.assertEqual(nm.min_denominator(point(500001, 1000000)), 1000000)
        self.assertEqual(nm.min_denominator(point(2, 4)), 2)
        self.assertTrue(nm.ratio_possible(point(500001, 1000000), 1000000))
        self.assertFalse(nm.ratio_possible(point(500001, 1000000), 999999))
        self.assertFalse(nm.ratio_possible(point(500000000001, 1000000000000), 10 ** 12 - 1))
        self.assertTrue(nm.ratio_possible(point(500000000001, 1000000000000), 10 ** 12))

    def test_a_citation_and_its_primary_are_one_value_only_with_the_denominator_of_the_primary(self):
        for mode, metric, variant in itertools.product(r7.MODES, r7.METRICS, r7.VARIANTS):
            self.assertEqual(state(r7.cited_ratio(mode, metric, variant, 200001)), "blocked", (mode, metric, variant))
            self.assertEqual(state(r7.cited_ratio(mode, metric, variant, 1000000)), "ready", (mode, metric, variant))


class OneObservationWhicheverRecordIsBound(unittest.TestCase):
    """A-132, A-133: the comparison reasons are a property of the observations, not of the record bound or of how it is cited."""

    def test_a_ratio_with_a_free_denominator_keeps_its_lattice_in_the_comparison(self):
        for mode, metric, variant in itertools.product(r7.MODES, r7.METRICS, r7.VARIANTS):
            for second in (2500, 155 * 16):                       # 74.84 is 1871/2500 only; 116/155 is 74.8387
                results = set()
                for bind, cite, reverse in itertools.product((0, 1), (True, False), (False, True)):
                    data = r7.ratio_case(mode, metric, variant, (ROUND("74.84"), 155, 1), [(EXACT("74.84"), second, 2)], bind=bind,
                                         same_run=False, group=None, places=2, cite=cite)
                    if reverse:
                        data["elements"] = data["elements"][::-1]
                    results.add((state(data), tuple(sorted(codes(data, COMPARISON)))))
                want = ("draft_only", ("numeric_selection_undisclosed",)) if second == 2500 else None
                if want:
                    self.assertEqual(results, {want}, (mode, metric, variant))
                else:
                    self.assertEqual(len(results), 1, (mode, metric, variant, results))
            ok = r7.ratio_case(mode, metric, variant, (ROUND("74.84"), 2500, 1), [(EXACT("74.84"), 2500, 2)], same_run=False, group=None, places=2)
            self.assertEqual(state(ok), "ready")

    def test_a_value_on_the_end_of_the_rounding_interval_is_held_with_or_without_a_second_record_of_the_observation(self):
        for mode, metric, variant in itertools.product(r7.MODES, r7.METRICS, r7.VARIANTS):
            alone = r7.ratio_case(mode, metric, variant, (r7.U("14.37"), 160, 1), places=2)
            added = r7.ratio_case(mode, metric, variant, (r7.U("14.37"), 160, 1), [(EXACT("14.375"), None, 1)], places=2)
            self.assertEqual(codes(alone), {"numeric_rounding_boundary"})
            self.assertEqual(codes(added), codes(alone))
            self.assertEqual(state(alone), state(added))
            self.assertEqual(state(r7.ratio_case(mode, metric, variant, (r7.U("14.37"), 159, 1), places=2)), "blocked")

    def test_the_same_printed_value_of_two_observations_that_cannot_be_one_value(self):
        for mode in r7.MODES:
            for bind, seed in itertools.product((0, 1), (None, 1)):
                data = r7.unknown_identity(mode, bind, seed)
                self.assertEqual(codes(data), {"numeric_competing_candidate"}, (mode, bind, seed))
                rev = copy.deepcopy(data)
                rev["elements"] = rev["elements"][::-1]
                self.assertEqual(codes(rev), {"numeric_competing_candidate"})
                more = with_more_records(data)
                self.assertNotEqual(state(more), "ready")
                self.assertTrue({"numeric_competing_candidate"} <= codes(more))
                self.assertEqual(state(r7.unknown_identity(mode, bind, seed, n2=10000)), "ready")
            self.assertEqual(codes(r7.unknown_identity(mode, 0, 2)), {"numeric_selection_undisclosed"})

    def test_the_identity_is_not_forced_by_the_printed_value(self):
        """The two observations stay two: the set of reasons of the unknown identity does not contain a contradiction of one observation."""
        for mode in r7.MODES:
            got = codes(r7.unknown_identity(mode, 0, 1))
            self.assertFalse(got & {"numeric_fact_contradiction", "numeric_fact_inconsistent"})


class NothingThatIsNotDecidedIsPassed(unittest.TestCase):
    """A question about the true values that cannot be decided is a hold, never a pass and never a block (A-131, A-133)."""

    def undecided_pair(self):
        iv = nm.Interval(nm.Fraction(49, 100), True, nm.Fraction(51, 100), True)
        lattice = factlib.Feasible(interval=iv, den=10 ** 8, ks=nm.success_range(iv, 10 ** 8), items=10 ** 8)
        ratio = factlib.Feasible(interval=iv, ratio_n=10 ** 6, items=10 ** 6)
        return lattice, ratio

    def test_a_lattice_and_a_free_denominator_too_large_to_be_decided_without_a_search_are_not_decided(self):
        lattice, ratio = self.undecided_pair()
        self.assertIsNone(factlib.can_be_equal(lattice, ratio))
        self.assertIsNone(factlib.can_be_equal(ratio, lattice))
        small = factlib.Feasible(interval=lattice.interval, den=1000, ks=nm.success_range(lattice.interval, 1000), items=1000)
        self.assertTrue(factlib.can_be_equal(small, ratio))

    def test_an_undecided_pair_is_a_hold_and_not_a_pass_in_every_consumer(self):
        for mode in r7.MODES:
            for bind in (0, 1):
                data = r7.unknown_identity(mode, bind, 1, n2=10000)
                self.assertEqual(state(data), "ready")
                with mock.patch.object(factlib, "can_be_equal", return_value=None):
                    self.assertEqual(state(data), "draft_only", (mode, bind))
                    self.assertIn("numeric_competing_candidate", evaluate(data)["reason_codes"])
                    self.assertNotIn("numeric_fact_inconsistent", evaluate(data)["reason_codes"])
            data = r7.cited_ratio(mode, "precision", "per_class", 1000000)
            self.assertEqual(state(data), "ready")
            with mock.patch.object(factlib, "can_be_equal", return_value=None):
                got = evaluate(data)
                self.assertEqual(got["submission"], "draft_only")
                self.assertIn("numeric_fact_incomplete", got["reason_codes"])
                self.assertNotIn("numeric_source_record_mismatch", got["reason_codes"])

    def test_empty_and_undecided_are_different_answers(self):
        lattice, ratio = self.undecided_pair()
        empty = factlib.Feasible(True, "x")
        self.assertTrue(factlib.can_be_equal(empty, ratio))
        far = factlib.Feasible(interval=nm.Interval(nm.Fraction(1, 10), True, nm.Fraction(2, 10), True), den=10 ** 8,
                               ks=(10 ** 7, 2 * 10 ** 7), items=10 ** 8)
        self.assertIs(factlib.can_be_equal(far, ratio), False)


class FeasibleSetsKeepTheirConstraints(unittest.TestCase):
    """Unit level: what a Feasible keeps (A-131, A-132) is what the comparison uses."""

    F = nm.Fraction

    def test_a_point_larger_than_the_old_search_limit_is_decided_exactly(self):
        point = nm.Interval(self.F(500001, 1000000), True, self.F(500001, 1000000), True)
        self.assertEqual(nm.ratio_values(point, 999999), [])
        self.assertEqual(nm.ratio_values(point, 1000000), [self.F(500001, 1000000)])
        self.assertEqual(nm.ratio_values(point, 10 ** 9), [self.F(500001, 1000000)])
        self.assertFalse(nm.ratio_possible(point, 999999))

    def test_the_ends_of_an_interval_count_as_they_are_included(self):
        open_low = nm.Interval(self.F(0), False, self.F(3, 10), True)
        self.assertEqual(nm.min_denominator(open_low), 4)
        self.assertEqual(nm.min_denominator(nm.Interval(self.F(0), True, self.F(3, 10), True)), 1)
        self.assertEqual(nm.min_denominator(nm.Interval(self.F(1, 3), False, self.F(1, 2), False)), 5)
        self.assertEqual(nm.min_denominator(nm.Interval(self.F(1, 3), True, self.F(1, 2), False)), 3)

    def test_two_ratio_sets_meet_where_the_smallest_denominator_of_the_common_part_fits_both_bounds(self):
        wide = factlib.Feasible(interval=nm.Interval(self.F(2, 10), True, self.F(8, 10), True), ratio_n=4, items=4)
        other = factlib.Feasible(interval=nm.Interval(self.F(55, 100), True, self.F(58, 100), True), ratio_n=1000, items=1000)
        self.assertIsNone(wide.values)
        self.assertIsNone(other.values)
        self.assertIs(factlib.can_be_equal(wide, other), False)          # 11/20 is the simplest ratio of the common part
        near = factlib.Feasible(interval=nm.Interval(self.F(45, 100), True, self.F(58, 100), True), ratio_n=1000, items=1000)
        self.assertIs(factlib.can_be_equal(wide, near), True)            # 1/2

    def test_a_set_of_at_most_two_values_is_compared_by_those_values_and_not_by_its_hull(self):
        third_half = factlib.Feasible(interval=nm.Interval(self.F(1, 3), True, self.F(1, 2), True), given_values=[self.F(1, 3), self.F(1, 2)])
        self.assertEqual(third_half.values, (self.F(1, 3), self.F(1, 2)))
        iv = nm.Interval(self.F(3, 10), True, self.F(55, 100), True)
        fifths = factlib.Feasible(interval=iv, den=5, ks=nm.success_range(iv, 5), items=5)      # 2/5 is in the hull of the two values only
        self.assertIs(factlib.can_be_equal(third_half, fifths), False)
        sixths = factlib.Feasible(interval=iv, den=6, ks=nm.success_range(iv, 6), items=6)       # 1/3 = 2/6 is one of them
        self.assertIs(factlib.can_be_equal(third_half, sixths), True)

    def test_a_ratio_set_keeps_its_bound_and_its_narrowed_values(self):
        narrowed = factlib.Feasible(interval=nm.Interval(self.F(74835, 100000), True, self.F(74845, 100000), True), ratio_n=155, items=155)
        self.assertEqual(narrowed.values, (self.F(116, 155),))
        self.assertTrue(factlib.can_hold(narrowed, self.F(116, 155)))
        self.assertFalse(factlib.can_hold(narrowed, self.F(1871, 2500)))
        self.assertEqual(narrowed.ratio_n, 155)


class UndecidedIsNeverAPassInTheHiddenConditionCheck(unittest.TestCase):
    def test_a_condition_of_another_setting_whose_value_cannot_be_decided_is_held(self):
        from .test_audit5 import SameObservationWhicheverRecordIsBound as S5
        builder = S5()
        for mode_bound in (False, True):
            data = builder.build(S5.RECORDS[2], S5.RECORDS[0], EXACT("74.84"), "none", "other-setting", mode_bound)
            self.assertEqual(state(data), "ready", mode_bound)
            with mock.patch.object(factlib, "can_be_equal", return_value=None):
                self.assertIn("numeric_condition_unreviewed", evaluate(data)["reason_codes"], mode_bound)


class AggregateValuesAreKept(unittest.TestCase):
    """A-134, A-135: what the constituent runs give is kept in the display check and in the later competition."""

    def test_a_recomputed_aggregate_in_the_display_check_whichever_aggregation_and_mode(self):
        for mode, agg in itertools.product(r7.MODES, ("mean", "median")):
            for parts, shown, want in ((("0.1", "0.3"), "0", "blocked"), (("99.9", "99.7"), "100", "blocked"),
                                       (("0.0", "0.0"), "0", "ready"), (("100.0", "100.0"), "100", "ready")):
                data = r7.aggregate_display(mode, agg, parts, shown)
                self.assertEqual(state(data), want, (mode, agg, parts))
                rev = copy.deepcopy(data)
                rev["elements"] = rev["elements"][::-1]
                self.assertEqual(state(rev), want)
                if want == "blocked":
                    self.assertIn("numeric_boundary_misrepresented", codes(with_more_records(data)))

    def test_a_recomputed_aggregate_in_the_competition_with_another_aggregate_observation(self):
        for mode, agg, runs in itertools.product(r7.MODES, ("mean", "median"), (False, True)):
            for h, want in (("50.04", "draft_only"), ("50.00", "ready"), ("51.00", "draft_only")):
                data = r7.two_groups(mode, agg, h, r7.H_RUNS[h] if runs else None)
                self.assertEqual(state(data), want, (mode, agg, runs, h))
                rev = copy.deepcopy(data)
                rev["elements"] = rev["elements"][::-1]
                self.assertEqual(state(rev), want)
                if want != "ready":
                    self.assertIn("numeric_competing_candidate", codes(with_more_records(data)))

    def test_another_group_alone_is_not_a_conflict(self):
        for mode in r7.MODES:
            self.assertEqual(state(r7.two_groups(mode, "mean", "50.00", None)), "ready")


class TheCapOfADiagnosticDoesNotDecideTheSeverity(unittest.TestCase):
    """A-136: the code and the severity of every finding are fixed before the report is shortened."""

    COUNTS = (19, 20, 21, 22)

    @staticmethod
    def finding(code, i):
        return evidence._r(code, "CL1", f"constituent {i}", fact=["E2", f"F{i}", 1])

    def mixes(self, n):
        hold, block = "numeric_fact_incomplete", "numeric_fact_inconsistent"
        yield "hold only", [self.finding(hold, i) for i in range(n)]
        yield "block only", [self.finding(block, i) for i in range(n)]
        yield "mixed, hold first", [self.finding(hold if i < n // 2 else block, i) for i in range(n)]
        yield "mixed, block first", [self.finding(block if i < n // 2 else hold, i) for i in range(n)]
        yield "mixed, alternating", [self.finding(hold if i % 2 else block, i) for i in range(n)]
        yield "one block among holds, last", [self.finding(block if i == n - 1 else hold, i) for i in range(n)]
        yield "one hold among blocks, last", [self.finding(hold if i == n - 1 else block, i) for i in range(n)]

    def test_the_set_of_codes_and_the_counts_per_code_survive_the_cap_in_every_order(self):
        cap = evidence.MAX_DETAILS
        for n in self.COUNTS:
            for name, found in self.mixes(n):
                want = {}
                for r in found:
                    want[r["code"]] = want.get(r["code"], 0) + 1
                for order in (found, found[::-1], found[1:] + found[:1]):
                    out = evidence.capped_findings("CL1", order)
                    self.assertEqual({r["code"] for r in out}, set(want), (n, name))
                    for code, count in want.items():
                        mine = [r for r in out if r["code"] == code]
                        omitted = [r for r in mine if "more" in r.get("refs", {})]
                        self.assertEqual(len(mine), min(count, cap) + (1 if count > cap else 0), (n, name, code))
                        self.assertEqual(sum(r["refs"]["more"] for r in omitted), max(0, count - cap), (n, name, code))
                        self.assertEqual(sum(1 for r in mine if "more" not in r.get("refs", {})), min(count, cap))
                        for r in omitted:
                            self.assertEqual(r["refs"]["targets"], r["refs"]["more"], "every finding here has its own target fact")
                            self.assertLessEqual(r["refs"]["targets"], r["refs"]["more"])

    def test_the_omission_line_never_has_a_code_of_its_own_choosing(self):
        for n in self.COUNTS:
            for name, found in self.mixes(n):
                out = evidence.capped_findings("CL1", found)
                for r in out:
                    self.assertIn(r["code"], {x["code"] for x in found})

    def test_the_state_of_a_case_does_not_depend_on_how_many_findings_there_are(self):
        """The related-record findings are injected (a real hold of this kind needs a search that A-131 removed); the state is that of the codes."""
        for mode in r7.MODES:
            for count in self.COUNTS:
                for name, found in self.mixes(count):
                    states = set()
                    for order in (found, found[::-1]):
                        data = r7.many_related(mode, 3)
                        with mock.patch.object(evidence, "related_consistency", lambda cid, a, binding, cache, o=order: evidence.capped_findings(cid, o)):
                            result = evaluate(data)
                        states.add((result["submission"], tuple(sorted(set(result["reason_codes"]) & {"numeric_fact_incomplete", "numeric_fact_inconsistent"}))))
                    want_codes = tuple(sorted({r["code"] for r in found}))
                    want = "blocked" if "numeric_fact_inconsistent" in want_codes else "draft_only"
                    self.assertEqual(states, {(want, want_codes)}, (mode, count, name))

    def test_real_records_in_both_orders_with_and_without_an_impossible_one(self):
        for mode, count in itertools.product(r7.MODES, self.COUNTS):
            for first in (False, True):
                self.assertEqual(state(r7.many_related(mode, count, broken_first=first)), "ready", (mode, count, first))
                for at in (0, count - 1):
                    got = evaluate(r7.many_related(mode, count, broken_at=at, broken_first=first))
                    self.assertEqual(got["submission"], "blocked")
                    self.assertIn("numeric_fact_inconsistent", got["reason_codes"])

    def test_other_capped_diagnostics_keep_their_own_code(self):
        """The other reports shortened at MAX_DETAILS (contradictions, boundaries, candidates) use the code of what they report."""
        import inspect
        source = inspect.getsource(evidence)
        self.assertNotIn('_r("numeric_fact_inconsistent", cid, f"... and', source)
        self.assertNotIn("more related record finding(s)\", more=len(found) - MAX_DETAILS", source)


class RequiredUnknownKeepsItsOwnReason(unittest.TestCase):
    """A-137: an unevaluated required check keeps its own named reason beside a reason of another check of the same claim."""

    def test_with_and_without_approvals_in_both_modes(self):
        variants = (dict(), dict(unknown_setting=True), dict(disagrees=True), dict(value="35.00"))
        for mode, approved, extra in itertools.product(r7.MODES, (False, True), variants):
            result = evaluate(r7.lit_mean(mode, approved, **extra))
            named = [x for x in result["reasons"] if x["code"] == "required_check_unknown" and x["subject"] == "CL1"]
            self.assertEqual([x["refs"]["check"] for x in named], ["selection"], (mode, approved, extra))
            self.assertEqual(result["claims"]["CL1"]["check_status"]["selection"], "unknown")

    def test_another_claim_or_an_approval_never_explains_it_and_its_own_reason_does(self):
        from refeval.evaluate import _finish
        claims = {"CL1": dict(checks=dict(selection="not_evaluated: no members")), "CL2": dict(checks=dict(selection="not_evaluated: no members"))}
        other = [dict(code="numeric_condition_unknown", subject="CL1", detail="")]
        r = _finish({}, other, claims=copy.deepcopy(claims))
        named = sorted((x["subject"] for x in r["reasons"] if x["code"] == "required_check_unknown"), key=repr)
        self.assertEqual(named, ["CL1", "CL2"])
        own = [dict(code="numeric_selection_undisclosed", subject="CL1", detail="")]
        r = _finish({}, own, claims=copy.deepcopy(claims))
        self.assertEqual(sorted((x["subject"] for x in r["reasons"] if x["code"] == "required_check_unknown"), key=repr), ["CL2"])
        direct = [dict(code="numeric_source_not_found", subject="CL1", detail="")]
        r = _finish({}, direct, claims=copy.deepcopy(claims))
        self.assertEqual(sorted((x["subject"] for x in r["reasons"] if x["code"] == "required_check_unknown"), key=repr), ["CL2"])

    def test_every_direct_cause_is_a_known_reason_of_a_known_check(self):
        for check, causes in vocab.DIRECT_CAUSES.items():
            self.assertIn(check, vocab.CHECK_REASONS)
            for code in causes:
                self.assertIn(code, vocab.REASONS, (check, code))


class EarlierApprovals(unittest.TestCase):
    def test_inputs_approved_under_p1b_1_5_do_not_meet_the_new_rules_automatically(self):
        """legacy5: ten inputs that 94bc1aa judged ready (six of them counterexamples of this audit, four normal controls) with the approvals made then."""
        rows = json.loads((HERE / "legacy5" / "frozen_94bc1aa.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 10)
        for row in rows:
            r = evaluate(row["input"])
            self.assertEqual(row["verdict_then"], "ready")
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])

    def test_the_same_inputs_with_approvals_made_now_are_judged_by_the_new_rules(self):
        """Fresh approvals on the normal controls are ready again, on the counterexamples they are not."""
        rows = r7.run_all()
        ok = [r for r in rows if r["submission"] == "ready"]
        self.assertGreater(len(ok), 60)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])


if __name__ == "__main__":
    unittest.main()
