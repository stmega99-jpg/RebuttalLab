"""A-169: the n_eval comparison of a retirement uses the evaluated items of the retirement candidates taken together (`joint`), not only those of
one record (`whole`). A small module of the mutant run; the whole set of cases is in tests.test_audit12."""
import unittest

from refeval import evaluate

from . import repro_audit13 as r13


def result(data):
    r = evaluate(data)
    return r["submission"], tuple(sorted(r["reason_codes"]))


HELD = ("draft_only", ("numeric_competing_candidate",))


class A169JointItems(unittest.TestCase):
    def test_the_minimal_configuration_stays_held(self):
        for m in r13.MODES:
            self.assertEqual(result(r13.build169(m)), HELD, m)
            self.assertEqual(result(r13.build169(m, retire=("E2", "E3", "E4"))), HELD, m)

    def test_precision_and_recall_with_counts_and_the_other_orders_stay_held(self):
        for m in r13.MODES:
            for metric in ("precision", "recall"):
                for order in ("12", "21"):
                    self.assertEqual(result(r13.build169(m, metric, order=order, by="P-rev")), HELD, (m, metric, order))
            self.assertEqual(result(r13.build169("independent", preselected=True)), HELD, m)

    def test_the_normal_controls_stay_ready(self):
        for m in r13.MODES:
            for kw in (dict(n3=1000), dict(seed5=5), dict(v2="50.1", e2_rule=None)):
                self.assertEqual(result(r13.build169(m, **kw)), ("ready", ()), (m, kw))


# ---------------------------------------------------------------- review of the twelfth-audit fixes: the aggregate guard and the fixed pool
def build_s_aggregate(mode, agg="mean", s1_rule="nearest_unspecified", s3=None, retire="duplicate_registration", by="P-rev"):
    """A literature aggregate (kind S): the claim quotes S1/FS1, the `agg` of a group G (k=2) of STUDY-1 rounded 74.84 under `s1_rule`. S3/FS3 is
    another record of the same observation, exact `s3` (default 74.845, an end of the rounding interval of 74.84), retired as `retire` by `by`
    (None: not retired). No constituent run is registered: the selection check stays unknown (required_check_unknown) in every variant."""
    from . import fixtures as fx
    resolve, entry_of = r13._ctl("resolve"), r13._ctl("entry_of")
    orig = fx.s_fact

    def aggregate(*a, **k):
        fact = orig(*a, **k)
        fact["aggregation"] = agg
        fact["value"] = r13.ROUND("74.84", s1_rule)
        fact["source"].update(statistic_role="aggregate", group_id="G", k=2)
        return fact
    c = fx.Case(mode)
    fx.s_fact = aggregate
    try:
        c.literature(value="74.84")
    finally:
        fx.s_fact = orig
    r13.say(c, "74.84", 2, aggregation=agg, selection="group_statistic", k=2)
    other = orig("FS3", value="74.84", aggregation=agg)
    other["value"] = r13.EXACT(s3 or "74.845")
    other["source"].update(statistic_role="aggregate", group_id="G", k=2)
    c.add("S3", "S", dict(title="Another record", facts=[other]))
    if retire:
        resolve(c, "RES-1", "retired", entry_of(c, "S3", "FS3"), reason=retire, by=by, at=400)
    return c.standard_approvals().finish()


def build_two_candidates(mode, v="50.5", order=("E2", "E7", "E3")):
    """build165 (config A, mean of the registered runs E3, E4 exact `v`) with a SECOND retirement candidate of the aggregate observation: E7/F7,
    rounded 50 nearest_unspecified like E2. E2 and E7 are retired as duplicate_registration and E3 as protocol_change, in `order`. Both E2 and E7
    are deferred to the check after the loop over the retirements."""
    resolve, entry_of = r13._ctl("resolve"), r13._ctl("entry_of")
    from .fixtures import Case
    c = Case(mode)
    one = dict(run_id="RUN-G", seed=1, run=r13.agg_run("G", 2, "RUN-G", 1), aggregation="mean", n_eval=1000)
    c.reset_fact(value="50", value_object=r13.ROUND("50", "nearest_even"), **one)
    r13.second(c, "E2", "F2", value="50", value_object=r13.ROUND("50", "nearest_unspecified"), **one)
    for eid, seed in (("E3", 1), ("E4", 3)):
        r13.second(c, eid, "F" + eid[1], cite=False, run_id=f"RUN-{seed}", seed=seed, run=r13.run("G", seed, f"RUN-{seed}"), value=v, value_object=r13.EXACT(v),
                   n_eval=1000)
    r13.second(c, "E7", "F7", value="50", value_object=r13.ROUND("50", "nearest_unspecified"), **one)
    r13.say(c, "50", 0, selection="group_statistic", aggregation="mean", k=2)
    for i, e in enumerate(order):
        why = "protocol_change" if e == "E3" else "duplicate_registration"
        resolve(c, f"RES-{i + 1}", "retired", entry_of(c, e, "F" + e[1]), reason=why, by="P-author", at=400 + 10 * i)
    return c.standard_approvals().finish()


ORDERS = (("E2", "E7", "E3"), ("E7", "E2", "E3"), ("E3", "E2", "E7"), ("E3", "E7", "E2"), ("E2", "E3", "E7"), ("E7", "E3", "E2"))


class A169AggregateGuard(unittest.TestCase):
    """Review issue 1: the deferred check runs only for kind-E aggregates. For any other record aggregate_feasible is the identity, so the deferred
    check would be `joint.boundary and not with_live.boundary`, which the A-158 check has already turned into a hold (it sets `compatible` to False
    before the deferral is reached). Widening the guard is therefore an equivalent mutant (recorded in P1B1-NUMERIC section 19.4); these controls
    pin the kind-S path, which the A-158 check alone judges."""

    def test_a_kind_s_aggregate_keeps_the_boundary_of_a_retired_duplicate(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for by in ("P-author", "P-rev"):
                    sub, codes = result(build_s_aggregate(m, agg, by=by))
                    self.assertNotEqual(sub, "ready", (m, agg, by))
                    self.assertIn("numeric_rounding_boundary", codes, (m, agg, by))
                    self.assertEqual(result(build_s_aggregate(m, agg, retire=None)), (sub, codes), (m, agg, by))

    def test_kind_s_aggregate_controls_have_no_boundary(self):
        for m in r13.MODES:
            for agg in ("mean", "median"):
                for kw in (dict(s1_rule="nearest_even"), dict(s3="74.84"), dict(s3="74.84", retire=None)):
                    self.assertEqual(result(build_s_aggregate(m, agg, **kw)), ("draft_only", ("required_check_unknown",)), (m, agg, kw))

    def test_aggregate_feasible_is_the_identity_outside_kind_e_aggregates(self):
        from refeval import evidence
        from refeval import facts as factlib
        from .fixtures import Case
        for data in (build_s_aggregate("independent"), r13.build165("independent", v="50.1")):
            facts = Case.__new__(Case)
            facts.inp = data
            pool = facts.facts()
            for f in pool:
                if f.kind == "E" and f.d["aggregation"] in ("mean", "median", "min", "max"):
                    continue
                fe = factlib.feasible([f])
                self.assertIs(evidence.aggregate_feasible(fe, [f], pool), fe, (f.eid, f.id))


class A169FixedPool(unittest.TestCase):
    """Review issue 2: the deferred check uses one pool. Only kind-E aggregates are deferred (issue 1), and the pool enters aggregate_state only
    through members_of, which takes single runs only: a deferred candidate that returns to A is never a constituent of another candidate, so
    no order of returns can change a verdict. With two deferred candidates of one aggregate, every order gives the same verdict."""

    def test_an_aggregate_is_never_a_constituent_of_another_aggregate(self):
        from refeval import evidence
        from .fixtures import Case
        data = build_two_candidates("independent")
        facts = Case.__new__(Case)
        facts.inp = data
        pool = facts.facts()
        aggregates = [f for f in pool if f.d["aggregation"] != "single"]
        self.assertEqual(len(aggregates), 3)
        for rep in aggregates:
            singles = [g for g in pool if g.d["aggregation"] == "single"]
            self.assertEqual(evidence.members_of(rep, pool), evidence.members_of(rep, singles), (rep.eid, rep.id))

    def test_two_deferred_candidates_are_held_in_every_order(self):
        for m in r13.MODES:
            for v in ("50.5", "49.5"):
                verdicts = {result(build_two_candidates(m, v, o)) for o in ORDERS}
                self.assertEqual(len(verdicts), 1, (m, v, verdicts))
                sub, codes = verdicts.pop()
                self.assertNotEqual(sub, "ready", (m, v))
                self.assertIn("numeric_rounding_boundary", codes, (m, v))

    def test_the_interior_control_is_ready_in_every_order(self):
        for m in r13.MODES:
            for o in ORDERS:
                self.assertEqual(result(build_two_candidates(m, "50.1", o)), ("ready", ()), (m, o))


if __name__ == "__main__":
    unittest.main()
