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


# ---- A-127, A-125: five rules, both scales, the ends 0 and 1; the judge decides membership with its own integer arithmetic
FIVE = ("nearest_even", "nearest_away", "nearest_unspecified", "truncate", "unknown")
PERCENT = ("0", "100", "0.0", "100.0", "50", "1", "99", "14.37", "74.84")
PROPORTION = ("0", "1", "0.0", "1.0", "0.5", "0.1437", "0.7484")


def member(k, n, value, scale, rule):
    """Is the true share k/n a value that prints as `value` under `rule`? All in integers: x = k * S * 10^p / n compared with the digits."""
    whole, _, frac = value.partition(".")
    p = len(frac)
    v = int(whole + frac)                                    # the printed value times 10^p (in its own scale)
    s = 100 if scale == "percent" else 1
    num, den = k * s * 10 ** p, n                            # x = num / den, in units of the last printed digit
    if rule == "truncate":
        return v * den <= num < (v + 1) * den
    if rule == "unknown":
        return (v - 1) * den <= num <= (v + 1) * den
    twice_lo, twice_hi = (2 * v - 1) * den, (2 * v + 1) * den      # 2x against 2v -+ 1
    if not twice_lo <= 2 * num <= twice_hi:
        return False
    if rule == "nearest_unspecified":
        return True
    on_end = 2 * num in (twice_lo, twice_hi)
    if not on_end:
        return True
    if rule == "nearest_away":
        return 2 * num == twice_lo                           # the lower end rounds up to v, the upper end away to v+1
    return v % 2 == 0                                        # nearest_even: an end belongs to v when v is even


def judge_ks(value, scale, rule, n):
    s = 100 if scale == "percent" else 1
    whole, _, frac = value.partition(".")
    v = int(whole + frac)
    p = len(frac)
    # outside x in [v-2, v+2] (in last-digit units) no rule admits k: a window that is provably enough, then every k in it
    lo = max(0, ((v - 2) * n) // (s * 10 ** p) - 1)
    hi = min(n, ((v + 2) * n) // (s * 10 ** p) + 1)
    return [k for k in range(lo, hi + 1) if member(k, n, value, scale, rule)]


def five_rule_tally():
    from refeval import numeric as nm
    out = dict(conditions=0, feasible=0, success_range=0, successes_possible=0, refine=0)
    for scale, values in (("percent", PERCENT), ("proportion", PROPORTION)):
        for value in values:
            for rule in FIVE:
                fv_obj = dict(original_string=value, scale=scale, exactness="rounded", rounding=rule)
                fv = nm.FactValue(fv_obj)
                for n in range(1, 1001):
                    ks = judge_ks(value, scale, rule, n)
                    out["conditions"] += 1
                    want = (ks[0], ks[-1]) if ks else None
                    out["success_range"] += nm.success_range(fv.interval(), n) != want
                    out["successes_possible"] += nm.successes_possible(fv, n) != bool(ks)
                    ref = nm.refine_successes(fv.interval(), n)
                    out["refine"] += bool(ks) and (ref.lo, ref.hi) != (F(ks[0], n), F(ks[-1], n))
                    fe = factlib.feasible([factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("F", value_object=fv_obj, n_eval=n))])
                    out["feasible"] += fe.empty != (not ks) or (bool(ks) and fe.ks != want)
    return out


class FiveRulesAndBothEnds(unittest.TestCase):
    def test_80000_conditions(self):
        out = five_rule_tally()
        self.assertEqual(out, dict(conditions=80000, feasible=0, success_range=0, successes_possible=0, refine=0))

    def test_zero_successes_are_possible_for_every_n(self):
        from refeval import numeric as nm
        fv = nm.FactValue(dict(original_string="0", scale="percent", exactness="rounded", rounding="nearest_even"))
        for n in (399, 400, 1000, 10 ** 6):
            self.assertEqual(nm.success_range(fv.interval(), n), (0, n // 200))     # 0 is even: the end 0.5 % belongs to it


def judge_ratio(value, exactness, rule, max_den):
    """A-125: is there p/q, 1 <= q <= max_den, that prints as the value (exact: equals it)? Every q, every p in a window, in integers."""
    whole, _, frac = value.partition(".")
    v, p = int(whole + frac), len(frac)
    for q in range(1, max_den + 1):
        for k in range(max(0, (v - 2) * q // (100 * 10 ** p) - 1), min(q, (v + 2) * q // (100 * 10 ** p) + 1) + 1):
            if exactness == "exact_decimal":
                if k * 100 * 10 ** p == v * q:
                    return True
            elif member(k, q, value, "percent", rule):
                return True
    return False


class RatioDenominators(unittest.TestCase):
    def test_small_denominators_against_the_enumeration(self):
        from refeval import numeric as nm
        compared = 0
        for value in ("74.84", "75", "14.37", "0", "100", "33.3"):
            for exactness, rule in (("rounded", "nearest_even"), ("rounded", "truncate"), ("rounded", "nearest_unspecified"), ("exact_decimal", None)):
                obj = dict(original_string=value, scale="percent", exactness=exactness, **({"rounding": rule} if rule else {}))
                fv = nm.FactValue(obj)
                for n in range(1, 160):
                    self.assertEqual(nm.ratio_possible(fv.interval(), n, fv.exact), judge_ratio(value, exactness, rule, n), (value, exactness, rule, n))
                    compared += 1
        self.assertEqual(compared, 6 * 4 * 159)

    def test_the_named_large_boundaries(self):
        from refeval import numeric as nm
        rounded = nm.FactValue(dict(original_string="74.84", scale="percent", exactness="rounded", rounding="nearest_even"))
        exact = nm.FactValue(dict(original_string="74.84", scale="percent", exactness="exact_decimal"))
        self.assertTrue(judge_ratio("74.84", "rounded", "nearest_even", 155) and not judge_ratio("74.84", "rounded", "nearest_even", 154))
        self.assertTrue(judge_ratio("74.84", "exact_decimal", None, 2500) and not judge_ratio("74.84", "exact_decimal", None, 2499))
        self.assertEqual([nm.ratio_possible(rounded.interval(), n, rounded.exact) for n in (10, 154, 155, 10 ** 12)], [False, False, True, True])
        self.assertEqual([nm.ratio_possible(exact.interval(), n, exact.exact) for n in (10, 2499, 2500, 10 ** 12)], [False, False, True, True])

    def test_beyond_the_search_limit_the_answer_is_undecided_not_false(self):
        from refeval import numeric as nm
        value = F(123456789, 10 ** 9)                       # a value whose smallest denominator may exceed the search limit
        self.assertIsNone(nm.ratio_possible(nm.Interval(value, True, value, True), 10 ** 12, value))
        self.assertTrue(nm.ratio_possible(nm.Interval(value, True, value, True), 10 ** 9, value) in (None, True))


if __name__ == "__main__":
    print(reference_tally())
    print(five_rule_tally())
