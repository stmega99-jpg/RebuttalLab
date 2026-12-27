"""An independent check of whole successes (A-101, A-103, A-105). For accuracy (standard, single) with n evaluated items, a test-only
judge enumerates EVERY number of successes k = 0..n, rounds 100*k/n (or k/n for the proportion scale) with its own integer arithmetic
under the stated rule and keeps the k that print as the reported value. It calls no rounding or success function of the evaluator.
The evaluator's answer (facts.feasible on one record with n_eval) must agree on: whether any k exists, the lowest and highest k,
whether k is unique, and the order of the possible values against a reference value. `python -B -m tests.test_numeric_oracle` prints
the tally of the reference case 74.84% (nearest_even, 2 places, n = 1..1000)."""
import math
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

    def test_a_single_point_is_decided_by_its_reduced_denominator_at_any_size(self):
        """A-131: no search limit: the value 123456789/10^9 (already reduced) needs a denominator of exactly 10^9."""
        from refeval import numeric as nm
        value = F(123456789, 10 ** 9)
        point = nm.Interval(value, True, value, True)
        self.assertEqual([nm.ratio_possible(point, n, value) for n in (10 ** 9 - 1, 10 ** 9, 10 ** 12)], [False, True, True])
        half = F(500001, 10 ** 6)
        self.assertEqual([nm.ratio_possible(nm.Interval(half, True, half, True), n) for n in (200000, 200001, 999999, 10 ** 6)], [False, False, False, True])

    def test_the_smallest_denominator_and_the_values_against_the_enumeration(self):
        from refeval import numeric as nm
        import random
        rng = random.Random(7)
        for _ in range(400):
            lo = F(rng.randint(0, 60), rng.randint(1, 60))
            hi = lo + F(rng.randint(0, 5), rng.randint(1, 80))
            iv = nm.Interval(lo / 10, rng.random() < .5, hi / 10, rng.random() < .5) if lo != hi else nm.Interval(lo / 10, True, hi / 10, True)
            n = rng.randint(1, 30)
            every = sorted({F(p, q) for q in range(1, n + 1) for p in range(q + 1) if iv.contains(F(p, q))})
            self.assertEqual(nm.ratio_possible(iv, n), bool(every), (iv.lo, iv.hi, n))
            self.assertEqual(nm.ratio_values(iv, n), every if len(every) <= 2 else None, (iv.lo, iv.lo_in, iv.hi, iv.hi_in, n))


# ---- A-132: the 1,800 conditions of a ratio whose denominator is free (1..n) ---------------------------------------------------------
# For a precision or recall without counts and n_eval = n, the true value is any p/q with 1 <= q <= n and 0 <= p <= q. The judge below
# enumerates every such fraction as a Fraction (its own integer arithmetic, no function of the evaluator) and answers, for each printed
# value and rounding rule: (1) is some fraction one that prints so, (2) can the true value be the printed value taken as an exact number
# (its reduced denominator is at most n), (3) are the possible values confined to the ends of the rounding interval (the printed value
# comes from nothing but a tie, so nearest_unspecified cannot be settled). The evaluator's answers: facts.feasible, facts.can_be_equal
# against an exact record of the printed value, and Feasible.boundary.
RATIO_N = (1, 2, 3, 4, 5, 8, 10, 15, 33, 63, 100, 154, 155, 159, 160, 161, 200, 250)
RATIO_SHOWN = ("14.37", "14.38", "74.84", "74.85", "74.8", "74.9", "61.00", "33.3", "12.5", "16.6", "0", "100", "50", "1", "2", "99", "0.1",
               "99.9", "25.0", "10.1")
RATIO_RULES = ("nearest_even", "nearest_away", "nearest_unspecified", "truncate", "unknown")


def fractions_upto(n):
    """Every distinct p/q in [0, 1] with 1 <= q <= n, as (p, q) in lowest terms."""
    out = []
    for q in range(1, n + 1):
        for p in range(q + 1):
            if math.gcd(p, q) == 1:
                out.append((p, q))
    return out


def prints_ratio(p, q, shown, rule):
    """Does p/q (a proportion) print as `shown` (a percent string) under the rule? Integers only."""
    whole, _, frac = shown.partition(".")
    places = len(frac)
    digits = int(whole + frac)
    num = p * 100 * 10 ** places                             # the value in units of the last printed digit is num / q
    if rule == "unknown":
        return (digits - 1) * q <= num <= (digits + 1) * q
    if rule == "truncate":
        return digits * q <= num < (digits + 1) * q
    low, high = (2 * digits - 1) * q, (2 * digits + 1) * q    # 2 * num against the two ends of the interval of `digits`
    if low < 2 * num < high:
        return True
    if 2 * num in (low, high):                               # a tie: which way it goes is the rule's; unspecified allows both
        if rule == "nearest_unspecified":
            return True
        if 2 * num == low:                                   # the lower end: a tie that rounds up
            return rule == "nearest_away" or digits % 2 == 0
        return rule == "nearest_even" and digits % 2 == 0    # the upper end: a tie that rounds down
    return False


def ratio_judge(shown, rule, n, fractions):
    """(some fraction prints so, the printed value as an exact number has a denominator of at most n, only interval ends are possible)."""
    hits = [(p, q) for p, q in fractions if prints_ratio(p, q, shown, rule)]
    exists = bool(hits)
    exact = F(F(shown) / 100).denominator <= n
    ends = False
    if hits and rule == "nearest_unspecified":
        half = F(1, 10 ** len(shown.partition(".")[2])) / 2
        edges = {(F(shown) - half) / 100, (F(shown) + half) / 100}
        ends = all(F(p, q) in edges and 0 < F(p, q) < 1 for p, q in hits) and len(hits) <= 2
    return exists, exact and exists, ends


def ratio_records(shown, rule, n):
    mk = lambda obj, **o: factlib.Fact(dict(id="E1", kind="E", version=1), base_fact(
        "F1", metric="precision", metric_variant="per_class", class_name="cat", value_object=obj, **o))
    rounded = mk(dict(original_string=shown, scale="percent", exactness="rounded", rounding=rule), n_eval=n)
    exact = mk(dict(original_string=shown, scale="percent", exactness="exact_decimal"))
    return rounded, exact


def ratio_oracle_tally():
    """The comparison of the 1,800 conditions: the judge against facts.feasible / can_be_equal / boundary. `conditions` is the number of
    conditions, `possible` those for which some fraction prints so, `existence_differs` the disagreements on that, `equal_wrong` the
    conditions where can_be_equal is true for a printed value that no fraction of the allowed denominators equals, `boundary_wrong` the
    disagreements on the boundary-only judgement."""
    out = dict(conditions=0, possible=0, existence_differs=0, equal_wrong=0, boundary_wrong=0)
    for n in RATIO_N:
        fractions = fractions_upto(n)
        for shown in RATIO_SHOWN:
            for rule in RATIO_RULES:
                exists, exact, ends = ratio_judge(shown, rule, n, fractions)
                rounded, exact_rec = ratio_records(shown, rule, n)
                fe = factlib.feasible([rounded])
                out["conditions"] += 1
                out["possible"] += exists
                out["existence_differs"] += (not fe.empty) != exists
                if exists and not fe.empty:
                    out["equal_wrong"] += factlib.can_be_equal(fe, factlib.feasible([exact_rec])) != exact
                    out["boundary_wrong"] += fe.boundary != ends
    return out


class RatioWithFreeDenominatorAgainstEnumeration(unittest.TestCase):
    def test_the_judge_itself_on_named_cases(self):
        fr = fractions_upto(160)
        self.assertEqual(ratio_judge("14.37", "nearest_unspecified", 160, fr), (True, False, True))      # 23/160 = 14.375, on the end only
        self.assertEqual(ratio_judge("14.37", "nearest_even", 160, fr)[0], False)
        self.assertEqual(ratio_judge("14.37", "nearest_unspecified", 159, fractions_upto(159))[0], False)
        self.assertEqual(ratio_judge("74.84", "nearest_even", 155, fractions_upto(155)), (True, False, False))   # 116/155 only; 74.84 % = 1871/2500
        self.assertEqual(ratio_judge("74.84", "nearest_even", 2500, [(1871, 2500)]), (True, True, False))

    def test_the_evaluator_agrees_on_all_1800_conditions(self):
        tally = ratio_oracle_tally()
        self.assertEqual(tally["conditions"], 1800)
        self.assertEqual(tally["existence_differs"], 0)
        self.assertEqual(tally["equal_wrong"], 0, tally)
        self.assertEqual(tally["boundary_wrong"], 0, tally)


# ---- A-138 (ratio part): 44,520 intervals around the multiples of 1/scale -------------------------------------------------------------
# n = 1,2,3,4,10,25,100,155,160,199 x scale = 10,100,1000 x j = 0..scale x the interval ((2j-1)/(2 scale), (2j+1)/(2 scale)) with its four
# kinds of ends (open or closed, each) x its part inside 0..1. The judge lists EVERY p/q (1 <= q <= n, 0 <= p <= q) as a sorted list of
# Fractions and cuts out the ones in the interval with its own comparisons; the evaluator's ratio_possible and ratio_values (at most two
# values, else None) are compared with it. No rounding or success function of the evaluator is used.
RATIO_SWEEP_N = (1, 2, 3, 4, 10, 25, 100, 155, 160, 199)
RATIO_SWEEP_SCALE = (10, 100, 1000)


def ratio_sweep_tally():
    import bisect
    from refeval import numeric as nm
    out = dict(conditions=0, possible=0, possible_differs=0, values_differs=0, clipped_differs=0)
    for n in RATIO_SWEEP_N:
        every = sorted({F(p, q) for q in range(1, n + 1) for p in range(q + 1)})
        for scale in RATIO_SWEEP_SCALE:
            for j in range(scale + 1):
                lo, hi = F(2 * j - 1, 2 * scale), F(2 * j + 1, 2 * scale)
                for lo_in in (False, True):
                    for hi_in in (False, True):
                        a = bisect.bisect_left(every, lo) if lo_in else bisect.bisect_right(every, lo)
                        b = bisect.bisect_right(every, hi) if hi_in else bisect.bisect_left(every, hi)
                        inside = every[a:b]
                        want = inside if len(inside) <= 2 else None
                        iv = nm.Interval(lo, lo_in, hi, hi_in)
                        clipped = iv.intersection(nm.Interval(F(0), True, F(1), True))
                        out["conditions"] += 1
                        out["possible"] += bool(inside)
                        out["possible_differs"] += nm.ratio_possible(iv, n) != bool(inside)
                        out["values_differs"] += nm.ratio_values(iv, n) != (want if inside else [])
                        if clipped is not None:
                            out["clipped_differs"] += nm.ratio_possible(clipped, n) != bool(inside) or \
                                nm.ratio_values(clipped, n) != (want if inside else [])
                        else:
                            out["clipped_differs"] += bool(inside)
    return out


class RatioSweepAgainstEnumeration(unittest.TestCase):
    def test_44520_conditions(self):
        tally = ratio_sweep_tally()
        self.assertEqual(tally["conditions"], 44520)
        self.assertEqual((tally["possible_differs"], tally["values_differs"], tally["clipped_differs"]), (0, 0, 0), tally)
        self.assertGreater(tally["possible"], 10000)


if __name__ == "__main__":
    print(reference_tally())
    print(five_rule_tally())
    print(ratio_oracle_tally())
    print(ratio_sweep_tally())
