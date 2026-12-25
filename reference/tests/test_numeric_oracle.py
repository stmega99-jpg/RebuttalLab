"""An independent check of whole successes (A-101, A-103, A-105). For accuracy (standard, single) with n evaluated items, a test-only
judge enumerates EVERY number of successes k = 0..n, rounds 100*k/n (or k/n for the proportion scale) with its own integer arithmetic
under the stated rule and keeps the k that print as the reported value. It calls no rounding or success function of the evaluator.
The evaluator's answer (facts.feasible on one record with n_eval) must agree on: whether any k exists, the lowest and highest k,
whether k is unique, and the order of the possible values against a reference value. `python -B -m tests.test_numeric_oracle` prints
the tally of the reference case 74.84% (nearest_even, 2 places, n = 1..1000)."""
import unittest
from fractions import Fraction as F

from refeval import facts as factlib

from .fixtures import base_fact


def prints_as(k, n, digits, places, scale, rule):
    """Does k/n print as the integer `digits` (the reported value times 10^places) under the rule? Integers only."""
    num = k * (100 if scale == "percent" else 1) * 10 ** places
    whole, rest = divmod(num, n)
    if rule == "truncate":
        return whole == digits
    twice = 2 * rest
    if twice > n:
        rounded = whole + 1
    elif twice < n:
        rounded = whole
    elif rule == "nearest_even":
        rounded = whole if whole % 2 == 0 else whole + 1
    else:                                                    # nearest_away
        rounded = whole + 1
    return rounded == digits


def judge(value, scale, rule, n):
    whole, _, frac = value.partition(".")
    places = len(frac)
    digits = int(whole + frac)
    return [k for k in range(n + 1) if prints_as(k, n, digits, places, scale, rule)]


def evaluator(value, scale, rule, n):
    d = base_fact("F1", value_object=dict(original_string=value, scale=scale, exactness="rounded", rounding=rule), n_eval=n)
    return factlib.feasible([factlib.Fact(dict(id="E1", kind="E", version=1), d)])


CASES = [("74.84", "percent", "nearest_even"), ("74.85", "percent", "nearest_even"), ("74.85", "percent", "nearest_away"),
         ("74.8", "percent", "truncate"), ("75", "percent", "nearest_even"), ("0.00", "percent", "nearest_even"),
         ("100.00", "percent", "nearest_even"), ("100.0", "percent", "truncate"), ("0.748", "proportion", "nearest_even"),
         ("0.5", "proportion", "nearest_away"), ("14.37", "percent", "nearest_even"), ("66.7", "percent", "nearest_even")]


def reference_tally(reference=F(7484, 10000)):
    out = dict(possible=0, impossible=0, above=0, below=0, equal=0, mixed=0)
    for n in range(1, 1001):
        ks = judge("74.84", "percent", "nearest_even", n)
        if not ks:
            out["impossible"] += 1
            continue
        out["possible"] += 1
        values = [F(k, n) for k in ks]
        if all(v > reference for v in values):
            out["above"] += 1
        elif all(v < reference for v in values):
            out["below"] += 1
        elif all(v == reference for v in values):
            out["equal"] += 1
        else:
            out["mixed"] += 1
    return out


class WholeSuccessesAgainstEnumeration(unittest.TestCase):
    def test_the_reference_case_has_the_counts_measured_independently(self):
        self.assertEqual(reference_tally(), dict(possible=51, impossible=949, above=27, below=24, equal=0, mixed=0))

    def test_every_case_and_every_n_from_1_to_1000(self):
        compared = 0
        for value, scale, rule in CASES:
            for n in range(1, 1001):
                ks = judge(value, scale, rule, n)
                fe = evaluator(value, scale, rule, n)
                with self.subTest(value=value, scale=scale, rule=rule, n=n):
                    self.assertEqual(fe.empty, not ks)
                    if ks:
                        self.assertEqual(ks, list(range(ks[0], ks[-1] + 1)), "the possible k of one printed value are contiguous")
                        self.assertEqual(fe.ks, (ks[0], ks[-1]))
                        self.assertEqual(fe.point is not None, len(ks) == 1)
                        ref = F(7484, 10000)
                        lo, hi = fe.interval.lo, fe.interval.hi
                        self.assertEqual(hi < ref, all(F(k, n) < ref for k in ks))
                        self.assertEqual(lo > ref, all(F(k, n) > ref for k in ks))
                compared += 1
        self.assertEqual(compared, len(CASES) * 1000)

    def test_the_named_boundary_cases(self):
        self.assertEqual(judge("100.0", "percent", "nearest_even", 5000), [4998, 4999, 5000])      # perfect accuracy is not proven
        self.assertEqual(evaluator("100.0", "percent", "nearest_even", 5000).ks, (4998, 5000))
        self.assertEqual(judge("100.0", "percent", "nearest_even", 1000), [1000])
        self.assertEqual(evaluator("100.0", "percent", "nearest_even", 1000).point, 1)
        self.assertEqual(judge("66.7", "percent", "nearest_even", 3), [2])
        self.assertEqual(judge("66.7", "percent", "nearest_even", 1000), [667])
        self.assertEqual(len(judge("74.8", "percent", "nearest_even", 5000)), 5)
        self.assertEqual(len(judge("74.8", "percent", "nearest_even", 4000)), 5)
        self.assertEqual(judge("14.37", "percent", "nearest_even", 160), [])                       # 23/160 = 14.375 rounds to 14.38
        self.assertTrue(evaluator("14.37", "percent", "nearest_even", 160).empty)
        self.assertEqual(judge("0.00", "percent", "nearest_even", 160), [0])

    def test_the_records_of_one_observation_against_the_enumeration(self):
        """A-101: the k that every record allows at once, enumerated, against facts.feasible on the three records."""
        for n in (701, 1000, 999, 1003, 160):
            both = sorted(set(judge("74.8", "percent", "nearest_even", n)) & set(judge("74.8", "percent", "truncate", n))
                          & set(judge("75", "percent", "nearest_even", n)))
            records = [base_fact("F1", value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="nearest_even")),
                       base_fact("F2", value_object=dict(original_string="74.8", scale="percent", exactness="rounded", rounding="truncate")),
                       base_fact("F3", value_object=dict(original_string="75", scale="percent", exactness="rounded", rounding="nearest_even"), n_eval=n)]
            fe = factlib.feasible([factlib.Fact(dict(id="E1", kind="E", version=1), d) for d in records])
            self.assertEqual(fe.empty, not both, n)
            if both:
                self.assertEqual(fe.ks, (both[0], both[-1]), n)

    def test_two_records_of_one_observation_against_the_enumeration(self):
        """A-101, A-111: every pair of printed values and rules over n = 1..200 items, and the counts of one record checked against its own
        printed value: the k that all constraints allow, enumerated, against facts.feasible (emptiness, lowest and highest k)."""
        values = ("74.8", "74.84", "74.9", "75")
        rules = ("nearest_even", "nearest_away", "truncate")
        compared = 0
        for n in range(1, 201):
            for v1 in values:
                for r1 in rules:
                    for v2 in values:
                        for r2 in rules:
                            both = sorted(set(judge(v1, "percent", r1, n)) & set(judge(v2, "percent", r2, n)))
                            mk = lambda fid, v, r, **o: factlib.Fact(dict(id="E1", kind="E", version=1), base_fact(
                                fid, value_object=dict(original_string=v, scale="percent", exactness="rounded", rounding=r), **o))
                            fe = factlib.feasible([mk("F1", v1, r1, n_eval=n), mk("F2", v2, r2)])
                            self.assertEqual(fe.empty, not both, (n, v1, r1, v2, r2))
                            if both:
                                self.assertEqual(fe.ks, (both[0], both[-1]), (n, v1, r1, v2, r2))
                            compared += 1
            for v1 in values:
                for k in range(n + 1):
                    ok = prints_as(k, n, int(v1.replace(".", "")), len(v1.partition(".")[2]), "percent", "nearest_even")
                    rec = factlib.Fact(dict(id="E1", kind="E", version=1), base_fact(
                        "F", value_object=dict(original_string=v1, scale="percent", exactness="rounded", rounding="nearest_even"),
                        observed_counts=dict(numerator=k, denominator=n), n_eval=n))
                    self.assertEqual(factlib.feasible([rec]).empty, not ok, (v1, k, n))
        self.assertEqual(compared, 200 * 144)


if __name__ == "__main__":
    print(reference_tally())
