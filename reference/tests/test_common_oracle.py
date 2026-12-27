"""An independent check of the common true value of three to five observations (A-140). A test-only judge lists the candidate true values
(every multiple of 1/4000 in 0.4..0.6, every k/n of the lattices used, every p/q of the denominators used) and keeps, for each observation,
the candidates that it allows, with its own integer arithmetic (no rounding or success function of the evaluator). The common true value
exists exactly when the intersection of these sets is not empty. The evaluator's answer (facts.can_all_equal over facts.feasible of each
record) must be True (proven possible) only when it exists and False (proven impossible) only when it does not; None (not decided) is a
hold. `wrong` counts a proof that the judge refutes (must be 0); `over_hold` counts a common value that exists but was not proven (reported
apart: a hold is allowed, never a wrong proof). `pairwise_only` counts sets in which each member meets the first one but that have no common value:
the sets (the first member being the bound record) for which a comparison of each other member with the bound record alone passes and is wrong. `python -B -m tests.test_common_oracle` prints the tally."""
import itertools
import random
import unittest
from fractions import Fraction as F

from refeval import facts as factlib

from .fixtures import base_fact
from .test_numeric_oracle import fractions_upto, prints_ratio

SHOWN = ("50", "50.0", "49.9", "50.1", "49.8", "50.2", "49")
RULES = ("nearest_even", "truncate")
LATTICES = (None, 10, 20, 40)                                # n_eval of an accuracy record; None: no number of items known
RATIO_NS = (2, 3, 4, 6)                                        # n_eval of a precision record without counts: any denominator up to n

GRID = [F(m, 4000) for m in range(1600, 2401)]                # the continuous candidates: ends of every interval are multiples of 1/2000
UNIVERSE = set(GRID)
for _n in LATTICES[1:]:
    UNIVERSE |= {F(k, _n) for k in range(_n + 1)}
UNIVERSE |= {F(p, q) for p, q in fractions_upto(max(RATIO_NS))}


def exact_value(shown):
    return F(shown) / 100


def accuracy_allows(spec):
    """The candidates an accuracy observation allows: (kind, shown, rule, n) -> frozenset."""
    kind, shown, rule, n = spec
    out = set()
    for v in UNIVERSE:
        if n is not None and ((v * n).denominator != 1 or not 0 <= v <= 1):
            continue
        if kind == "exact":
            ok = v == exact_value(shown)
        else:
            ok = prints_ratio(v.numerator, v.denominator, shown, rule)
        if ok:
            out.add(v)
    return frozenset(out)


def precision_allows(spec):
    """A precision observation without counts: the true value is p/q for any 1 <= q <= n (reduced denominator at most n)."""
    kind, shown, rule, n = spec
    out = set()
    for v in UNIVERSE:
        if v.denominator > n:
            continue
        if (v == exact_value(shown)) if kind == "exact" else prints_ratio(v.numerator, v.denominator, shown, rule):
            out.add(v)
    return frozenset(out)


def accuracy_fact(spec):
    kind, shown, rule, n = spec
    obj = dict(original_string=shown, scale="percent", exactness="exact_decimal") if kind == "exact" else \
        dict(original_string=shown, scale="percent", exactness="rounded", rounding=rule)
    return factlib.Fact(dict(id="E1", kind="E", version=1), base_fact("F1", value_object=obj, n_eval=n))


def precision_fact(spec):
    kind, shown, rule, n = spec
    obj = dict(original_string=shown, scale="percent", exactness="exact_decimal") if kind == "exact" else \
        dict(original_string=shown, scale="percent", exactness="rounded", rounding=rule)
    return factlib.Fact(dict(id="E1", kind="E", version=1), base_fact(
        "F1", metric="precision", metric_variant="per_class", class_name="cat", value_object=obj, n_eval=n))


def accuracy_specs():
    specs = [("exact", s, None, n) for s in SHOWN for n in LATTICES]
    specs += [("rounded", s, r, n) for s in SHOWN for r in RULES for n in LATTICES]
    return specs


SHOWN_P = ("50", "33.3", "33", "66.7", "67", "25", "75", "0", "100", "40", "60")


def precision_specs():
    specs = [("exact", s, None, n) for s in SHOWN_P for n in RATIO_NS]
    specs += [("rounded", s, r, n) for s in SHOWN_P for r in RULES for n in RATIO_NS]
    return specs


def sets_of(specs, allows, make):
    """Keep the observations that are possible on their own (an impossible one is a contradiction reported elsewhere, not a competitor)."""
    out = []
    for spec in specs:
        allowed = allows(spec)
        fe = factlib.feasible([make(spec)])
        if bool(allowed) == fe.empty:
            raise AssertionError(f"{spec}: the judge says {len(allowed)} candidates, the evaluator says empty={fe.empty}")
        if allowed:
            out.append((spec, allowed, fe))
    return out


def tally(items, combos):
    out = dict(conditions=0, possible=0, impossible=0, proved_true=0, proved_false=0, undecided=0, wrong=0, over_hold=0, pairwise_only=0,
               sizes={})
    for combo in combos:
        chosen = [items[i] for i in combo]
        common = frozenset.intersection(*[c[1] for c in chosen])
        verdict = factlib.can_all_equal([c[2] for c in chosen])
        out["conditions"] += 1
        out["sizes"][len(combo)] = out["sizes"].get(len(combo), 0) + 1
        out["possible" if common else "impossible"] += 1
        if verdict is True:
            out["proved_true"] += 1
            out["wrong"] += not common
        elif verdict is False:
            out["proved_false"] += 1
            out["wrong"] += bool(common)
        else:
            out["undecided"] += 1
            out["over_hold"] += bool(common)
        if not common and all(chosen[0][1] & c[1] for c in chosen[1:]):         # the first is the bound record: each other meets it
            out["pairwise_only"] += 1
    return out


def combos_of(count, size, seed):
    """All sets of three; seeded samples (each in a random order, repetitions allowed) of four and five."""
    if size == 3:
        return list(itertools.combinations(range(count), 3))
    rnd = random.Random(seed)
    return [tuple(rnd.randrange(count) for _ in range(size)) for _ in range(6000)]


def all_tallies():
    out = {}
    for name, specs, allows, make in (("accuracy", accuracy_specs(), accuracy_allows, accuracy_fact),
                                      ("precision", precision_specs(), precision_allows, precision_fact)):
        items = sets_of(specs, allows, make)
        out[name] = {size: tally(items, combos_of(len(items), size, 140 + size)) for size in (3, 4, 5)}
    return out


class CommonValueAgainstEnumeration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # an observation that the judge and the evaluator disagree about being possible at all is a failure of the tests, not of the set-up
        # (a failing set-up would remove the tests of the class from the count of a run, and a mutation could pass for a broken run)
        cls.tallies, cls.failure = {}, None
        try:
            cls.tallies = all_tallies()
        except AssertionError as exc:
            cls.failure = exc

    def setUp(self):
        self.assertIsNone(self.failure)

    def test_no_wrong_proof(self):
        for name, by_size in self.tallies.items():
            for size, t in by_size.items():
                self.assertEqual(t["wrong"], 0, (name, size, t))

    def test_over_hold_is_reported_apart(self):
        # a hold on a set that has a common value is allowed (never a wrong proof); the counts are the report, nothing is hidden in `wrong`
        for name, by_size in self.tallies.items():
            for size, t in by_size.items():
                self.assertEqual(t["over_hold"], 0, (name, size, t))

    def test_the_sets_are_not_trivial(self):
        for name, by_size in self.tallies.items():
            for size, t in by_size.items():
                self.assertGreater(t["possible"], 100 if name == "accuracy" else 0, (name, size))   # ratios of small denominators are sparse
                self.assertGreater(t["impossible"], 100, (name, size))
                if name == "accuracy":
                    self.assertGreater(t["pairwise_only"], 0, (name, size))

    def test_order_does_not_matter(self):
        items = sets_of(accuracy_specs(), accuracy_allows, accuracy_fact)
        rnd = random.Random(7)
        for combo in combos_of(len(items), 4, 3)[:800]:
            fes = [items[i][2] for i in combo]
            expected = factlib.can_all_equal(fes)
            rnd.shuffle(fes)
            self.assertEqual(factlib.can_all_equal(fes), expected)

    def test_the_pair_is_the_set_of_two(self):
        items = sets_of(accuracy_specs(), accuracy_allows, accuracy_fact)
        for i, j in itertools.combinations(range(0, len(items), 3), 2):
            self.assertEqual(factlib.can_be_equal(items[i][2], items[j][2]), factlib.can_all_equal([items[i][2], items[j][2]]))


if __name__ == "__main__":
    for name, by_size in all_tallies().items():
        for size, t in by_size.items():
            print(name, size, t)
