"""An independent check of the mean of k runs over one n (A-138, A-139). For small configurations a test-only judge enumerates the whole
numbers of successes of every run (its own integer arithmetic, `member`: the rounding rule decides membership), takes EVERY combination
of them, and keeps the sums S that print as the reported mean (S / (k n) against the reported value under its rule). From that set it
answers: (1) does a possible mean exist, (2) its range and (3) its lattice (denominator k n, lowest and highest S), (4) can it be equal
to an exact value (the exact value is a member of the set), (5) is it confined to the ends of the rounding interval of an unspecified
rule. The evaluator's answer is evidence.aggregate_feasible (and evidence.recompute for the verdict) with facts.can_be_equal. No
rounding or success function of the evaluator is used by the judge. The tally also counts separately the normal cases the evaluator
would hold without need (`over_held`) and the abnormal ones it would let pass (`under_held`)."""
import itertools
import unittest
from fractions import Fraction as F

from refeval import evidence
from refeval import facts as factlib

from .test_numeric_oracle import member

ROUNDED = lambda v, rule: dict(original_string=v, scale="percent", exactness="rounded", rounding=rule)
EXACT = lambda v: dict(original_string=v, scale="percent", exactness="exact_decimal")
RUN = lambda group, seed: dict(run_id=f"RUN-{seed}", seed=seed, protocol_id="PROT-1", statistic_role="single_run", group_id=group, k=None)
AGG = lambda group, k, rid: dict(run_id=rid, seed=1, protocol_id="PROT-1", statistic_role="aggregate", group_id=group, k=k)


def digits_text(d, places):
    """The text of the integer d in units of 10^-places."""
    sign = "-" if d < 0 else ""
    d = abs(d)
    if places == 0:
        return f"{sign}{d}"
    return f"{sign}{d // 10 ** places}.{str(d % 10 ** places).zfill(places)}"


def printed(k, n, places, rule):
    """The text of 100*k/n at `places` decimals under a rule, with its own integer arithmetic (nearest_even or truncate only)."""
    whole, rest = divmod(k * 100 * 10 ** places, n)
    if rule == "nearest_even":
        if 2 * rest > n or (2 * rest == n and whole % 2):
            whole += 1
    return digits_text(whole, places)


def probe_text(value):
    """The percent text of an exact share (the test only uses shares whose percent has at most 4 decimals)."""
    scaled = value * 100 * 10 ** 4
    assert scaled.denominator == 1, value
    return digits_text(scaled.numerator, 4)


def fact(fid, group, aggregation, run, value_object, n_eval=None):
    return factlib.Fact(dict(id="E-" + fid, kind="E", version=1), _base(fid, aggregation, run, value_object, n_eval))


def _base(fid, aggregation, run, value_object, n_eval):
    from .fixtures import base_fact
    return base_fact(fid, aggregation=aggregation, run=run, run_id=run["run_id"], seed=run["seed"], value_object=value_object, n_eval=n_eval)


def judge(n, k, run_values, shown, rule):
    """(the sorted sums S whose S/(k n) print as `shown`, the ends of the rounding interval of `shown` as shares)."""
    per_run = []
    for value, run_rule in run_values:
        per_run.append([x for x in range(n + 1) if member(x, n, value, "percent", run_rule)])
    if not all(per_run):
        return None, None
    sums = sorted({sum(c) for c in itertools.product(*per_run)})
    possible = [s for s in sums if member(s, k * n, shown, "percent", rule)]
    whole, _, frac = shown.partition(".")
    half = F(1, 10 ** len(frac)) / 2
    ends = {(F(shown) - half) / 100, (F(shown) + half) / 100}
    return possible, ends


def evaluate_config(n, k, run_values, shown, rule, probes):
    """-> the tally of one configuration against the judge."""
    tally = dict(conditions=1, possible=0, existence=0, range=0, lattice=0, equal_wrong=0, over_held=0, under_held=0, undecided=0,
                 boundary=0, noncontiguous=0, probes=0)
    possible, ends = judge(n, k, run_values, shown, rule)
    if possible is None:
        return None                                     # a run that cannot print so is not a configuration of this oracle
    runs = [fact(f"R{i}", "G", "single", RUN("G", i + 1), ROUNDED(v, r), n_eval=n) for i, (v, r) in enumerate(run_values)]
    agg = fact("A", "G", "mean", AGG("G", k, "RUN-G"), ROUNDED(shown, rule))
    pool = runs + [agg]
    base = factlib.feasible([agg])
    fe = evidence.aggregate_feasible(base, [agg], pool)
    verdict, _ = evidence.recompute("mean", [factlib.feasible([r]) for r in runs], base.interval)
    if possible and possible != list(range(possible[0], possible[-1] + 1)):
        tally["noncontiguous"] += 1
    tally["possible"] += bool(possible)
    if not possible:
        # no mean is possible: the verdict says so (the reported record itself stays, nothing else is invented)
        tally["existence"] += verdict != "impossible"
        tally["under_held"] += verdict != "impossible"
        return tally
    tally["existence"] += verdict == "impossible" or not fe.lattice
    if not fe.lattice:
        return tally
    tally["range"] += fe.interval.lo != F(possible[0], k * n) or fe.interval.hi != F(possible[-1], k * n)
    tally["lattice"] += fe.den != k * n or fe.ks != (possible[0], possible[-1])
    # matchability against exact values: every probe is a share; it can be the mean iff it is S/(k n) for a possible S
    for share in probes:
        h = fact("H", "H", "mean", AGG("H", k, "RUN-H"), EXACT(probe_text(share)))
        got = factlib.can_be_equal(fe, factlib.feasible([h]))
        want = (share * k * n).denominator == 1 and int(share * k * n) in set(possible)
        tally["probes"] += 1
        if got is None:
            tally["undecided"] += 1
        elif got and not want:
            tally["under_held"] += 1
            tally["equal_wrong"] += 1
        elif want and not got:
            tally["over_held"] += 1
            tally["equal_wrong"] += 1
    # the end check: confined to the ends of an unspecified rule's interval
    if rule == "nearest_unspecified":
        want = len(possible) <= 2 and all(F(s, k * n) in ends and 0 < F(s, k * n) < 1 for s in possible)
        tally["boundary"] += fe.boundary != want
    return tally


CONFIGS_K2 = (1, 2, 4, 5, 10)             # n with k n dividing 10^4 / 100: exact probes
CONFIGS_K3 = (1, 2, 3, 4)
RULES = ("nearest_even", "truncate", "nearest_unspecified")


def mean_oracle_tally():
    total = dict(conditions=0, possible=0, existence=0, range=0, lattice=0, equal_wrong=0, over_held=0, under_held=0, undecided=0,
                 boundary=0, noncontiguous=0, probes=0)
    for k, ns in ((2, CONFIGS_K2), (3, CONFIGS_K3), (4, (1, 2))):
        for n in ns:
            for places in (0, 1):
                texts = sorted({printed(x, n, places, "nearest_even") for x in range(n + 1)}, key=F)
                lows = texts if n <= 4 else texts[::2]
                combos = itertools.combinations_with_replacement(lows, k) if k == 2 else itertools.combinations_with_replacement(lows[:4], k)
                for values in combos:
                    run_values = [(v, "nearest_even") for v in values]
                    means = sorted({F(s, k * n) for s in range(k * n + 1)})
                    for rule in RULES:
                        for mean_places in (0, 1):
                            for center in (F(sum(F(v) for v in values), k * 100),):
                                shown_digits = int(center * 100 * 10 ** mean_places)
                                for delta in (-1, 0, 1):
                                    shown = digits_text(max(0, shown_digits + delta), mean_places)
                                    probes = []
                                    if k in (2, 4):
                                        probes = [F(s, k * n) for s in range(k * n + 1)] + [F(2 * s + 1, 2 * k * n) for s in range(k * n)]
                                    t = evaluate_config(n, k, run_values, shown, rule, probes)
                                    if t is not None:
                                        for key in total:
                                            total[key] += t[key]
    return total


class MeanOfRunsAgainstEnumeration(unittest.TestCase):
    def test_every_combination_of_whole_successes(self):
        t = mean_oracle_tally()
        self.assertGreater(t["conditions"], 1000)
        self.assertGreater(t["possible"], 500)
        self.assertEqual({k: t[k] for k in ("existence", "range", "lattice", "equal_wrong", "boundary", "noncontiguous", "undecided")},
                         dict(existence=0, range=0, lattice=0, equal_wrong=0, boundary=0, noncontiguous=0, undecided=0), t)
        self.assertEqual((t["over_held"], t["under_held"]), (0, 0), t)

    def test_the_named_cases(self):
        # A-138: 0.1 and 0.3 over 10000 items shown as 0: the mean prints as 0 but every possible sum is above 0
        possible, _ = judge(10000, 2, [("0.1", "nearest_even"), ("0.3", "nearest_even")], "0", "nearest_even")
        self.assertTrue(possible and possible[0] > 0)
        # A-139: 20.00 and 80.00 over 100000 items, shown 50.0: 50.04 is out of range, 50.004 on the lattice, 50.001 off the lattice at 10000
        possible, _ = judge(10, 2, [("20", "nearest_even"), ("80", "nearest_even")], "50", "nearest_even")
        self.assertEqual(possible, [10])


if __name__ == "__main__":
    print(mean_oracle_tally())
