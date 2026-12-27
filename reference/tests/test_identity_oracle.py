"""An independent check of the run count (A-94, DOTS supplement). For every multiset of at most 5 single-run records of one group and
protocol over run ids {R1, R2, R3} and seeds {1, 2, 3, unknown}, a test-only judge enumerates EVERY set partition of the records (52 for
5 records) and keeps those that the identity rule allows: records proven the same observation are in one part, records known to be
distinct runs are not. The number of parts is a possible number of runs; the count condition of a claim over k runs holds for certain
only when every allowed partition has exactly k parts. The judge implements the identity rule from SPEC.md section 13.13 itself on plain
values and uses no counting function of the evaluator.

The evaluator's verdict on the count (evidence.run_count on its observation classes) is compared with the judge: a pass that the judge
does not confirm is a WRONG PASS, a refusal that the judge does not confirm is a WRONG REFUSAL, a hold where the judge has a definite
answer is a SAFE HOLD. The first two must be zero; the tally of all of them is printed by `python -B -m tests.test_identity_oracle`."""
import itertools
import unittest

from refeval import evaluate, evidence
from refeval import facts as factlib

from .fixtures import Case, base_fact

RUN_IDS = ("R1", "R2", "R3")
SEEDS = (1, 2, 3, None)
KINDS = [(r, s) for r in RUN_IDS for s in SEEDS]


def judge_relation(a, b):
    """The identity rule on plain (run_id, seed) values of one protocol and group (written from the specification, not imported)."""
    if a == b:
        return "same"
    if a[0] != b[0] and a[1] is not None and b[1] is not None and a[1] != b[1]:
        return "distinct"
    return "unknown"


def partitions(items):
    """Every set partition of a list (as lists of index lists)."""
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for smaller in partitions(rest):
        for i in range(len(smaller)):
            yield smaller[:i] + [[first] + smaller[i]] + smaller[i + 1:]
        yield [[first]] + smaller


def judge(records):
    """(min, max) of the number of runs over the allowed partitions, or None when no partition is allowed."""
    sizes = []
    idx = list(range(len(records)))
    for p in partitions(idx):
        part_of = {i: n for n, part in enumerate(p) for i in part}
        ok = True
        for i, j in itertools.combinations(idx, 2):
            rel = judge_relation(records[i], records[j])
            if (rel == "same" and part_of[i] != part_of[j]) or (rel == "distinct" and part_of[i] == part_of[j]):
                ok = False
                break
        if ok:
            sizes.append(len(p))
    return (min(sizes), max(sizes)) if sizes else None


def as_facts(records):
    out = []
    for n, (rid, seed) in enumerate(records):
        d = base_fact(f"F{n}", run_id=rid, seed=seed, run=dict(run_id=rid, seed=seed, protocol_id="PROT-1", statistic_role="single_run",
                                                              group_id="G", k=None))
        out.append(factlib.Fact(dict(id="E1", kind="E", version=1), d))
    return out


def tally(max_size=5, ks=(1, 2, 3, 4, 5)):
    counts = dict(conditions=0, agree=0, safe_hold=0, wrong_pass=[], wrong_refusal=[])
    for size in range(1, max_size + 1):
        for records in itertools.combinations_with_replacement(KINDS, size):
            truth = judge(list(records))
            classes = evidence.observation_classes(as_facts(records))
            for k in ks:
                counts["conditions"] += 1
                state, _ = evidence.run_count(classes, k)
                if truth is None:
                    good = state == "contradiction"
                    counts["agree" if good else "wrong_pass"] += 1 if good else 0
                    if not good:
                        counts["wrong_pass"].append((records, k, state))
                    continue
                lo, hi = truth
                if state == "ok":
                    if lo == hi == k:
                        counts["agree"] += 1
                    else:
                        counts["wrong_pass"].append((records, k, state, truth))
                elif state == "excess":
                    if lo > k:
                        counts["agree"] += 1
                    else:
                        counts["wrong_refusal"].append((records, k, state, truth))
                elif state == "contradiction":
                    counts["wrong_refusal"].append((records, k, state, truth))
                else:                                            # fewer or ambiguous: a hold
                    definite = lo == hi == k or lo > k
                    counts["safe_hold" if definite else "agree"] += 1
    return counts


def bound_tally(max_size=5):
    """A-117: the lower bound L itself against the judge's minimum number of runs, and the upper bound U against its maximum."""
    counts = dict(inputs=0, lower_differs=[], upper_differs=[])
    for size in range(1, max_size + 1):
        for records in itertools.combinations_with_replacement(KINDS, size):
            truth = judge(list(records))
            classes = evidence.observation_classes(as_facts(records))
            counts["inputs"] += 1
            if evidence.distinct_lower_bound(classes) != truth[0]:
                counts["lower_differs"].append((records, evidence.distinct_lower_bound(classes), truth))
            if len(classes) != truth[1]:
                counts["upper_differs"].append((records, len(classes), truth))
    return counts


class IdentityOracle(unittest.TestCase):
    def test_the_lower_and_upper_bounds_are_the_least_and_largest_number_of_runs(self):
        result = bound_tally()
        self.assertEqual(result["inputs"], 6187)
        self.assertEqual(result["lower_differs"], [])
        self.assertEqual(result["upper_differs"], [])

    def test_the_judge_counts_the_partitions_of_five_records(self):
        self.assertEqual(sum(1 for _ in partitions(list(range(5)))), 52)

    def test_no_wrong_pass_and_no_wrong_refusal_up_to_five_records(self):
        result = tally()
        self.assertEqual(result["conditions"], 6187 * 5)
        self.assertEqual(result["wrong_pass"], [])
        self.assertEqual(result["wrong_refusal"], [])
        # the lower bound is exact under the current rule (the distinct graph is perfect), so there is no safe hold either
        self.assertEqual(result["safe_hold"], 0)

    def test_a_count_that_the_evaluator_passes_reaches_ready_only_when_the_judge_confirms_it(self):
        """Through evaluate: the bound run R0/0 is 74.84, every other record is 61.00, best of k runs. A ready verdict needs the count."""
        checked = 0
        for size in range(1, 4):
            for records in itertools.combinations_with_replacement(KINDS, size):
                for k in (2, 3):
                    case = Case()
                    case.reset_fact(run=dict(run_id="R0", seed=0, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None),
                                    run_id="R0", seed=0, value_object=dict(original_string="74.84", scale="percent", exactness="exact_decimal"))
                    facts = [base_fact(f"F{n}", run_id=r, seed=s, value="61.00",
                                       run=dict(run_id=r, seed=s, protocol_id="PROT-1", statistic_role="single_run", group_id="G", k=None))
                             for n, (r, s) in enumerate(records)]
                    case.add("E2", "E", dict(facts=facts))
                    from .controls_p1b1 import pct, restate
                    restate(case, pct(2, decimal="74.84"), f"The accuracy of ours was 74.84% on the example-set test split (best of {k} runs).",
                            selection="best_of_runs", k=k)
                    result = evaluate(case.standard_approvals().finish())
                    truth = judge([("R0", 0)] + list(records))
                    if result["submission"] == "ready":
                        self.assertEqual(truth, (k, k), (records, k))
                    checked += 1
        self.assertGreater(checked, 300)

    def test_adding_a_record_never_lowers_the_proven_lower_bound(self):
        """A known excess is never lost by adding records (the lower bound is exact and monotone)."""
        for size in range(1, 5):
            for records in itertools.combinations_with_replacement(KINDS, size):
                before = evidence.distinct_lower_bound(evidence.observation_classes(as_facts(records)))
                for extra in KINDS:
                    after = evidence.distinct_lower_bound(evidence.observation_classes(as_facts(records + (extra,))))
                    self.assertGreaterEqual(after, before, (records, extra))

    def test_a_greedy_clique_in_a_fixed_order_can_miss_what_the_matching_finds(self):
        """The matching is exact where a single greedy pass from the first record is not (the reason the greedy pass is not used)."""
        found = None
        for records in itertools.combinations_with_replacement(KINDS, 4):
            classes = evidence.observation_classes(as_facts(records))
            reps = [c[0] for c in classes]
            chosen = []
            for r in reps:
                if all(factlib.observation_relation(r, x) == "distinct" for x in chosen):
                    chosen.append(r)
            if len(chosen) < evidence.distinct_lower_bound(classes):
                found = records
                break
        self.assertIsNotNone(found)


# ---------------------------------------------------------------- A-141: several protocols (an independent oracle, written from SPEC.md 13.5 / 13.14)
PROTOCOLS = ("P1", "P2")
MULTI_RUN_IDS = ("R1", "R2")
MULTI_SEEDS = (1, 2, None)
MULTI_KINDS = [(p, r, sd) for p in PROTOCOLS for r in MULTI_RUN_IDS for sd in MULTI_SEEDS]      # 12 kinds: run ids are reused across protocols


def judge_relation_multi(a, b):
    """The rule of A-141 on plain (protocol_id, run_id, seed) values: same when all equal; distinct when the protocols differ; distinct
    when the run ids differ and both seeds are known and differ; unknown otherwise."""
    if a == b:
        return "same"
    if a[0] != b[0]:
        return "distinct"
    if a[1] != b[1] and a[2] is not None and b[2] is not None and a[2] != b[2]:
        return "distinct"
    return "unknown"


def judge_multi(records):
    """(min, max) number of runs over every set partition the rule allows (the same discipline as `judge`)."""
    sizes = []
    idx = list(range(len(records)))
    for p in partitions(idx):
        part_of = {i: n for n, part in enumerate(p) for i in part}
        if all(not ((judge_relation_multi(records[i], records[j]) == "same" and part_of[i] != part_of[j])
                    or (judge_relation_multi(records[i], records[j]) == "distinct" and part_of[i] == part_of[j]))
               for i, j in itertools.combinations(idx, 2)):
            sizes.append(len(p))
    return (min(sizes), max(sizes)) if sizes else None


def as_facts_multi(records, group="G"):
    out = []
    for n, (prot, rid, seed) in enumerate(records):
        d = base_fact(f"F{n}", run_id=rid, seed=seed, run=dict(run_id=rid, seed=seed, protocol_id=prot, statistic_role="single_run",
                                                              group_id=group, k=None))
        out.append(factlib.Fact(dict(id="E1", kind="E", version=1), d))
    return out


def multi_tally(max_size=5, ks=(1, 2, 3, 4, 5)):
    counts = dict(inputs=0, conditions=0, lower_differs=[], upper_differs=[], wrong_pass=[], wrong_refusal=[], safe_hold=0, sum_differs=[])
    for size in range(1, max_size + 1):
        for records in itertools.combinations_with_replacement(MULTI_KINDS, size):
            truth = judge_multi(list(records))
            classes = evidence.observation_classes(as_facts_multi(records))
            lower = evidence.distinct_lower_bound(classes)
            counts["inputs"] += 1
            if lower != truth[0]:
                counts["lower_differs"].append((records, lower, truth))
            if len(classes) != truth[1]:
                counts["upper_differs"].append((records, len(classes), truth))
            per_protocol = sum(judge([(r, s) for p, r, s in records if p == prot])[0] for prot in {p for p, _, _ in records})
            if per_protocol != truth[0]:
                counts["sum_differs"].append((records, per_protocol, truth))
            for k in ks:
                counts["conditions"] += 1
                state, _ = evidence.run_count(classes, k)
                lo, hi = truth
                if state == "ok":
                    if not lo == hi == k:
                        counts["wrong_pass"].append((records, k, state, truth))
                elif state == "excess":
                    if not lo > k:
                        counts["wrong_refusal"].append((records, k, state, truth))
                elif state == "contradiction":
                    counts["wrong_refusal"].append((records, k, state, truth))
                elif lo == hi == k or lo > k:
                    counts["safe_hold"] += 1
    return counts


class MultiProtocolOracle(unittest.TestCase):
    def test_the_multi_protocol_bounds_and_counts_agree_with_every_set_partition(self):
        result = multi_tally()
        self.assertEqual(result["inputs"], sum(len(list(itertools.combinations_with_replacement(MULTI_KINDS, n))) for n in range(1, 6)))
        self.assertEqual(result["conditions"], result["inputs"] * 5)
        self.assertEqual(result["lower_differs"], [])
        self.assertEqual(result["upper_differs"], [])
        self.assertEqual(result["wrong_pass"], [])
        self.assertEqual(result["wrong_refusal"], [])
        self.assertEqual(result["safe_hold"], 0)

    def test_the_least_number_of_runs_is_the_sum_over_the_protocols(self):
        self.assertEqual(multi_tally()["sum_differs"], [])

    def test_a_run_id_reused_under_another_protocol_is_another_observation(self):
        a, b = as_facts_multi([("P1", "R1", 1), ("P2", "R1", 1)])
        self.assertEqual(factlib.observation_relation(a, b), "distinct")
        a, b = as_facts_multi([("P1", "R1", None), ("P2", "R1", None)])
        self.assertEqual(factlib.observation_relation(a, b), "distinct")
        self.assertEqual(evidence.run_count(evidence.observation_classes(as_facts_multi([("P1", "R1", 1), ("P2", "R1", 1)])), 1)[0], "excess")

    def test_one_protocol_keeps_its_rule(self):
        for a, b, expected in ((("P1", "R1", 1), ("P1", "R1", 2), "unknown"), (("P1", "R1", 1), ("P1", "R2", 1), "unknown"),
                               (("P1", "R1", 1), ("P1", "R2", None), "unknown"), (("P1", "R1", 1), ("P1", "R2", 2), "distinct"),
                               (("P1", "R1", 1), ("P1", "R1", 1), "same")):
            fa, fb = as_facts_multi([a, b])
            self.assertEqual(factlib.observation_relation(fa, fb), expected, (a, b))

    def test_the_same_group_name_under_two_protocols_is_counted_per_protocol(self):
        records = [("P1", "R1", 1), ("P1", "R2", 2), ("P2", "R1", None)]
        self.assertEqual(evidence.distinct_lower_bound(evidence.observation_classes(as_facts_multi(records, group="G"))), 3)

    def test_more_than_the_general_clique_limit_of_classes_is_exact_with_several_protocols(self):
        """30 classes (above GENERAL_CLIQUE_LIMIT = 24): the bound does not use the clique search or the greedy pass, so it is exact."""
        self.assertGreater(30, evidence.GENERAL_CLIQUE_LIMIT)
        protocols = [(f"P{i}", f"R{j}", j) for i in range(2) for j in range(1, 16)]               # all distinct inside a protocol, and across
        self.assertEqual(evidence.distinct_lower_bound(evidence.observation_classes(as_facts_multi(protocols))), 30)
        # inside one protocol 15 classes share run id R1 (seeds 1..15): one run id gives one run at most; with 2 protocols, L = 2
        same_run = [(f"P{i}", "R1", j) for i in range(2) for j in range(1, 16)]
        self.assertEqual(evidence.distinct_lower_bound(evidence.observation_classes(as_facts_multi(same_run))), 2)
        # 3 protocols, each a full 3 x 3 grid of run ids and seeds (27 classes): a complete bipartite graph has a matching of 3 by hand
        grid = [(f"P{i}", f"R{r}", sd) for i in range(3) for r in range(1, 4) for sd in range(1, 4)]
        classes = evidence.observation_classes(as_facts_multi(grid))
        self.assertEqual(len(classes), 27)
        self.assertGreater(len(classes), evidence.GENERAL_CLIQUE_LIMIT)
        self.assertEqual(evidence.distinct_lower_bound(classes), 9)
        self.assertEqual(evidence.run_count(classes, 9)[0], "ambiguous")

    def test_an_injected_general_relation_keeps_its_documented_scope(self):
        """Only the actual rule has a guaranteed exact bound; an injected relation is exact up to 24 classes and a valid lower bound above."""
        class Item:
            def __init__(self, i):
                self.eid, self.id, self.version, self.i = "E1", str(i), 1, i
        items = [Item(i) for i in range(30)]
        rel = lambda a, b: "distinct" if a.i != b.i else "same"
        self.assertEqual(evidence.distinct_lower_bound(evidence.observation_classes(items, rel), rel), 30)


class InjectedRelations(unittest.TestCase):
    """Relations that the current input form cannot express (SPEC.md 13.13), checked on the relation itself."""

    class Item:
        def __init__(self, name):
            self.eid, self.id, self.version = "E1", name, 1

    def relation(self, table):
        def rel(a, b):
            return table.get((a.id, b.id)) or table.get((b.id, a.id)) or "unknown"
        return rel

    def test_same_same_distinct_is_a_contradiction_of_the_identity_records(self):
        a, b, c = (self.Item(n) for n in "ABC")
        rel = self.relation({("A", "B"): "same", ("B", "C"): "same", ("A", "C"): "distinct"})
        classes = evidence.observation_classes([a, b, c], rel)
        self.assertEqual(len(classes), 1, "same is closed transitively")
        self.assertEqual(evidence.run_count(classes, 1, rel)[0], "contradiction")
        self.assertEqual(evidence.run_count(classes, 3, rel)[0], "contradiction")

    def test_an_odd_cycle_of_five_distinct_pairs_is_never_a_confirmed_count_of_two(self):
        items = [self.Item(str(i)) for i in range(5)]
        rel = self.relation({(str(i), str((i + 1) % 5)): "distinct" for i in range(5)})
        classes = evidence.observation_classes(items, rel)
        state, detail = evidence.run_count(classes, 2, rel)
        self.assertEqual(state, "ambiguous")                     # L = 2 (largest clique), U = 5: held, never ready; 3 runs at least in truth
        self.assertEqual(detail, (2, 5))
        self.assertNotEqual(evidence.run_count(classes, 2, rel)[0], "ok")

    def test_the_odd_cycle_cannot_be_written_with_run_ids_and_seeds(self):
        """Every pair that is not distinct must share its run id or its seed; the five such pairs form another 5-cycle, and a record has
        one run id and one seed, so the shared values would colour the edges of an odd cycle with two colours: impossible."""
        found = False
        for records in itertools.product([(r, s) for r in range(4) for s in range(4)], repeat=5):     # 16^5 inputs; a record of an unknown seed is in no distinct pair
            if all(judge_relation(records[i], records[(i + 1) % 5]) == "distinct" for i in range(5)) and \
                    all(judge_relation(records[i], records[(i + 2) % 5]) != "distinct" for i in range(5)):
                found = True
                break
        self.assertFalse(found)


if __name__ == "__main__":
    import json
    result = tally()
    bounds = bound_tally()
    print(json.dumps(dict(inputs=bounds["inputs"], lower_differs=len(bounds["lower_differs"]), upper_differs=len(bounds["upper_differs"]))))
    print(json.dumps(dict(conditions=result["conditions"], agree=result["agree"], safe_hold=result["safe_hold"],
                          wrong_pass=len(result["wrong_pass"]), wrong_refusal=len(result["wrong_refusal"]))))
