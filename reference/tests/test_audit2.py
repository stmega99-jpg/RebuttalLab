"""Tests of the second independent audit (A-83 .. A-92) that are not single controls: the order of intervals, transformations that must
not change a verdict, the independence of the numeric verdict from joint conditions."""
import itertools
import json
import unittest
from fractions import Fraction as F

from refeval import evaluate, numeric as nm, vocab

from . import repro_audit2 as r2
from .controls_p1b1 import conflicting, finished, lit, pct, restate, second
from .fixtures import SLOTS, Case, base_fact


def iv(original, rounding="nearest_even", exactness="rounded"):
    value = dict(original_string=original, scale="percent", exactness=exactness)
    if exactness == "rounded":
        value["rounding"] = rounding
    return nm.FactValue(value).interval()


class IntervalOrder(unittest.TestCase):
    """A-83: the order of two reported values is decided by their intervals, the ends included."""

    def test_adjacent_values_under_every_rounding_rule(self):
        table = {"nearest_even": True, "nearest_away": True, "nearest_unspecified": False, "truncate": True, "unknown": False}
        for rule, expected in table.items():
            low, high = iv("74.84", rule), iv("74.85", rule)
            self.assertEqual(low.certainly_less(high), expected, rule)
            self.assertFalse(high.certainly_less(low), rule)
        self.assertTrue(iv("74.84", exactness="exact_decimal").certainly_less(iv("74.85", exactness="exact_decimal")))

    def test_the_even_and_the_odd_side(self):
        # 74.84 (even) owns the end 74.845, 74.85 (odd) does not: the end belongs to one of them only
        self.assertTrue(iv("74.84").certainly_less(iv("74.85")))
        # 74.85 (odd) does not own 74.845 (its lower end); 74.86 (even) owns 74.855: 74.85's upper end is excluded as well
        self.assertTrue(iv("74.85").certainly_less(iv("74.86")))
        self.assertTrue(iv("74.83").certainly_at_most(iv("74.84")))

    def test_equal_and_unordered_values(self):
        a = iv("74.84")
        self.assertFalse(a.certainly_less(iv("74.84")) or iv("74.84").certainly_less(a))
        self.assertFalse(iv("74.84", "unknown").certainly_less(iv("74.85", "unknown")))
        self.assertTrue(iv("74.84", "unknown").intersects(iv("74.85", "unknown")))

    def test_near_zero_and_one_hundred(self):
        self.assertTrue(iv("0.00").certainly_less(iv("0.01")))
        self.assertTrue(iv("99.99").certainly_less(iv("100.00")))
        self.assertFalse(iv("100.00").certainly_less(iv("99.99")))

    def test_every_pair_of_neighbours_by_a_second_method(self):
        """The same ordering from membership on a grid (step 1/20000 holds every end): certainly_less(a, b) exactly when no value of a
        reaches a value of b."""
        grid = [F(m, 20000) for m in range(-5, 4100)]
        for rule in ("nearest_even", "nearest_away", "nearest_unspecified", "truncate", "unknown"):
            for n in range(0, 40):
                a, b = iv(f"{n / 100:.2f}", rule), iv(f"{(n + 1) / 100:.2f}", rule)
                a_points, b_points = [x for x in grid if a.contains(x)], [x for x in grid if b.contains(x)]
                self.assertEqual(a.certainly_less(b), max(a_points) < min(b_points), (rule, n))
                self.assertEqual(a.intersects(b), bool(set(a_points) & set(b_points)), (rule, n))


class Transformations(unittest.TestCase):
    """A-85: renaming facts and elements, adding a duplicate and reordering never change a verdict."""

    @staticmethod
    def verdict(data):
        r = evaluate(data)
        return r["submission"], sorted(r["reason_codes"])

    def test_max_over_runs_does_not_depend_on_ids(self):
        results = {str(self.verdict(r2.max_ids(a, z, e1, e2, o))) for a, z in (("A", "Z"), ("Z", "A"), ("F10", "F2"), ("m", "b"))
                   for e1, e2, o in (("E2", "E3", "F9"), ("EV", "EW", "G1"), ("E9", "E5", "a"))}
        self.assertEqual(results, {str(("ready", []))})

    def test_a_duplicate_of_any_run_under_any_id_changes_nothing(self):
        results = {str(self.verdict(r2.dup_case(which, fid, eid))) for which in ("bound", "other") for fid in ("F3", "A0", "zz") for eid in ("E2", "EQ")}
        self.assertEqual(results, {str(("ready", []))})

    def test_many_copies_of_one_observation_are_one_run(self):
        for copies in (1, 2, 5):
            case = r2.Case()
            case.reset_fact(run=r2.run("G", 1, "RUN-1"))
            facts = [base_fact(f"C{i}", run_id="RUN-2", seed=2, run=r2.run("G", 2, "RUN-2"), value="61.00") for i in range(copies)]
            case.add("E2", "E", dict(facts=facts))
            restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 2 runs).", selection="best_of_runs", k=2)
            self.assertEqual(self.verdict(finished(case)), ("ready", []), copies)

    def test_the_run_of_the_other_side_in_every_order_of_registration(self):
        for order in itertools.permutations(("A", "B", "C")):
            case = r2.Case()
            case.reset_fact(run=r2.run("G", 1, "RUN-1"))
            runs = {"A": base_fact("FA", run_id="RUN-2", seed=2, run=r2.run("G", 2, "RUN-2"), value="61.00"),
                    "B": base_fact("FB", run_id="RUN-3", seed=3, run=r2.run("G", 3, "RUN-3"), value="62.00"),
                    "C": base_fact("FC", run_id="RUN-3", seed=3, run=r2.run("G", 3, "RUN-3"), value="62.00")}
            case.add("E2", "E", dict(facts=[runs[o] for o in order]))
            restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 3 runs).", selection="best_of_runs", k=3)
            self.assertEqual(self.verdict(finished(case)), ("ready", []), order)


class JointConditions(unittest.TestCase):
    """A-92: a joint condition (satisfied or violated, approved) never changes the numeric verdict of the same claim."""

    SCENARIOS = {
        "normal": lambda m: Case(m),
        "value mismatch": lambda m: _with_fact(m, value="61.00"),
        "contradiction": lambda m: conflicting(Case(m)),
        "counts": lambda m: _with_fact(m, observed_counts=dict(numerator=70, denominator=100), n_eval=100),
        "no binding": lambda m: _no_binding(m),
        "source": lambda m: _bad_source(m),
    }

    @staticmethod
    def numeric(result):
        return sorted(c for c in result["reason_codes"] if vocab.REASONS[c][1] in ("numeric", "evidence", "document") or c in ("claim_template_mismatch",))

    def build(self, name, mode, joint):
        case = self.SCENARIOS[name](mode)
        if joint:
            import copy
            j2 = copy.deepcopy(case.inp["joint_conditions"][0])
            j2.update(id="J2", requires_approval=True)
            if joint == "violated":
                j2["params"] = dict(field="dataset", resolvers=dict(E1="F1"))
                case.set_content("R1", dict(case.el("R1")["content"], dataset="other-set"))
                case.refresh_deps()
            case.inp["joint_conditions"].append(j2)
        case.standard_approvals()
        if joint:
            case.approve("joint", "J2", "AP-j2", **({"level": "independent", "approver": "P-rev"} if mode == "independent" else {}))
        return case.finish()

    def test_twelve_pairs_and_the_violated_variants(self):
        for name in self.SCENARIOS:
            for mode in ("self_confirmed", "independent"):
                base = evaluate(self.build(name, mode, None))
                holds = evaluate(self.build(name, mode, "holds"))
                broken = evaluate(self.build(name, mode, "violated"))
                self.assertEqual(self.numeric(holds), self.numeric(base), (name, mode))
                self.assertEqual(self.numeric(broken), self.numeric(base), (name, mode))
                self.assertIn("joint_condition_violated", broken["reason_codes"], (name, mode))
                self.assertNotIn("joint_condition_violated", holds["reason_codes"], (name, mode))
                self.assertEqual(holds["submission"], base["submission"], (name, mode))


def _with_fact(mode, **over):
    case = Case(mode)
    if "value" in over:
        case.reset_fact(value=over.pop("value"))
    else:
        case.reset_fact(**over)
    return case


def _no_binding(mode):
    case = Case(mode)
    case.claim()["numeric_bindings"] = []
    return case


def _bad_source(mode):
    case = Case(mode).literature()
    case.el("T1")["content"]["check"]["source"]["locator"] = "Table-9"
    from refeval import element_digest
    case.el("T1")["content_digest"] = element_digest("T", case.el("T1")["content"])
    case.refresh_deps()
    return case


if __name__ == "__main__":
    unittest.main()
