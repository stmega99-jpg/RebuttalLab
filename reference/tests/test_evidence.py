"""Evidence checks beyond the controls: the contradiction inside A cannot be hidden (A-63), duplicates are not corroboration (A-65),
size limits come before any pairwise work (D-10)."""
import itertools
import time
import unittest

from refeval import evaluate

from .controls_p1b1 import conflicting, restate, second
from .fixtures import SLOTS, Case, base_fact


def codes(case):
    r = evaluate(case.finish())
    return r["submission"], set(r["reason_codes"]), r


class ContradictionCannotBeHidden(unittest.TestCase):
    """E1 RUN-1 74.84, E2 RUN-1 61.00 (the same observation), E3 RUN-2 74.84: whichever fact is bound, whichever citations and
    whichever order, the contradiction of E1 and E2 stays."""

    def build(self, bound, cites, order, mode="self_confirmed", approve=True):
        case = conflicting(Case(mode))
        second(case, "E3", "F3", run_id="RUN-3", seed=3, value="74.84")
        case.claim()["cites"] = [c for c in ("E1", "E2", "E3", "S1") if c in cites]
        case.bind("CL1", bound, {"E1": "F1", "E2": "F2", "E3": "F3"}[bound])
        case.inp["elements"].sort(key=lambda e: order.index(e["id"]) if e["id"] in order else 99)
        return case.standard_approvals() if approve else case

    def test_every_binding_citation_and_order(self):
        count = 0
        for bound in ("E1", "E2", "E3"):
            for cites in (("E1", "E2", "E3"), (bound,), (bound, "S1")):
                for order in itertools.permutations(("E1", "E2", "E3")):
                    state, found, _ = codes(self.build(bound, cites, order))
                    self.assertIn("numeric_fact_contradiction", found, (bound, cites, order))
                    self.assertEqual(state, "blocked")
                    count += 1
        self.assertEqual(count, 54)

    def test_approvals_of_any_kind_do_not_remove_it(self):
        for mode in ("self_confirmed", "independent"):
            state, found, _ = codes(self.build("E3", ("E3",), ("E3", "E2", "E1"), mode))
            self.assertIn("numeric_fact_contradiction", found)

    def test_a_disclosed_selection_does_not_remove_it(self):
        case = self.build("E1", ("E1", "E2", "E3"), ("E1", "E2", "E3"), approve=False)
        for selection in ("only_result", "preselected_run", "best_of_runs"):
            case.claim()["rendering"]["slots"]["selection"] = selection
            case.claim()["rendering"]["slots"]["k"] = 2 if selection == "best_of_runs" else None
            if selection != "best_of_runs":
                del case.claim()["rendering"]["slots"]["k"]
            _, found, _ = codes(case)
            self.assertIn("numeric_fact_contradiction", found, selection)

    def test_the_removal_of_the_contradicting_fact_needs_a_record(self):
        """Deleting E2 from the elements is not a way out: its register row stays and nothing records why it went."""
        case = conflicting(Case())
        case.inp["elements"] = [e for e in case.inp["elements"] if e["id"] != "E2"]
        case.inp["claims"][0]["cites"].remove("E2")
        case.inp["document"]["includes"] = [i for i in case.inp["document"]["includes"] if i != "E2"]
        _, found, _ = codes(case.standard_approvals())
        self.assertIn("evidence_change_unrecorded", found)

    def test_a_contradiction_of_another_estimand_stops_nothing_else(self):
        case = Case()
        case.add("E2", "E", dict(facts=[base_fact("F2", entity="other", run_id="RUN-1", seed=1, value="61.00"),
                                        base_fact("F3", entity="other", run_id="RUN-1", seed=1, value="80.00")]))
        state, found, _ = codes(case.standard_approvals())
        self.assertEqual((state, found), ("ready", set()))


class DuplicatesAreNotCorroboration(unittest.TestCase):
    def test_the_same_observation_registered_again_does_not_raise_k(self):
        run = dict(run_id="RUN-1", seed=1, protocol_id="PROT-1", statistic_role="single_run", group_id="GRP-1", k=None)
        case = Case()
        case.reset_fact(run=run)
        second(case, run=dict(run))                                       # E2 is the observation of E1 again, under another id
        restate(case, SLOTS["value"], "The accuracy of ours was 74.8% on the example-set test split (best of 2 runs).",
                selection="best_of_runs", k=2)
        state, found, _ = codes(case.standard_approvals())
        self.assertIn("numeric_selection_undisclosed", found, "one observation registered twice is still one run")
        self.assertEqual(state, "draft_only")

    def test_the_identity_notes_are_recorded(self):
        case = second(Case(), run_id="RUN-2", seed=1)
        _, _, result = codes(case.standard_approvals())
        self.assertEqual(result["claims"]["CL1"]["checks"]["notes"], ["same_value_identity_unconfirmed: E1/F1 E2/F2"])


class SeveralClaimsOneRelevantSet(unittest.TestCase):
    """A-82: claims that depend on one relevant set A share its pair work and do not multiply the diagnostics without bound."""

    def test_the_findings_of_a_core_key_are_computed_once_and_the_report_is_capped(self):
        from refeval import evidence
        from .perf_multiclaim import many_claims
        calls = []
        original = evidence.core_findings
        evidence.core_findings = lambda a: (calls.append(len(a)), original(a))[1]
        try:
            r = evaluate(many_claims(10, 120))
        finally:
            evidence.core_findings = original
        self.assertEqual(len(calls), 1, "one relevant set, one pass over its pairs")
        contradictions = [x for x in r["reasons"] if x["code"] == "numeric_fact_contradiction"]
        self.assertEqual(len(contradictions), 10 * (evidence.MAX_DETAILS + 1), "at most MAX_DETAILS lines and one summary per claim")
        self.assertEqual(sum("more pair(s)" in x["detail"] for x in contradictions), 10)
        self.assertIn("numeric_fact_contradiction", r["reason_codes"])


class SizeLimits(unittest.TestCase):
    def test_too_many_facts_are_refused_before_any_pairwise_work(self):
        case = Case()
        case.add("E2", "E", dict(facts=[base_fact(f"G{i}", run_id=f"R{i}", seed=i) for i in range(50)]))
        for n in range(3, 11):
            case.add(f"E{n}", "E", dict(facts=[base_fact(f"G{i}", run_id=f"R{n}-{i}", seed=i) for i in range(50)]))
        started = time.time()
        r = evaluate(case.finish())
        self.assertEqual(r["submission"], "blocked")
        self.assertIn("input_invalid", r["reason_codes"])
        self.assertLess(time.time() - started, 5)

    def test_the_largest_accepted_input_is_evaluated_in_bounded_time(self):
        case = Case()
        for n in range(2, 9):                                              # 7 * 50 + 1 = 351 facts, all of one core key
            case.add(f"E{n}", "E", dict(facts=[base_fact(f"G{i}", run_id=f"R{n}-{i}", seed=i + 1000 * n) for i in range(50)]))
        started = time.time()
        r = evaluate(case.standard_approvals().finish())
        self.assertLess(time.time() - started, 30)
        self.assertNotIn("input_invalid", r["reason_codes"])

    def test_a_list_beyond_its_limit_is_refused_before_anything_is_computed(self):
        case = Case()
        for n in range(600):
            case.add(f"X{n + 10}", "X", dict(note="filler"))
        r = evaluate(case.finish())
        self.assertEqual((r["submission"], r["reason_codes"]), ("blocked", ["input_invalid"]))
        self.assertIn("too_many_items", r["reasons"][0]["detail"])

    def test_deep_and_huge_inputs_are_refused_without_a_crash(self):
        data = Case().finish()
        deep = cur = {}
        for _ in range(40):
            cur["x"] = {}
            cur = cur["x"]
        data["elements"][0]["content"] = {"facts": [], "deep": deep}
        self.assertIn("input_invalid", evaluate(data)["reason_codes"])
        data = Case().finish()
        data["elements"][0]["content"] = {"facts": [], "wide": list(range(300000))}
        self.assertIn("input_invalid", evaluate(data)["reason_codes"])
        data = Case().finish()
        cur = deep = {}
        for _ in range(5000):                                              # far beyond the interpreter's recursion limit
            cur["x"] = {}
            cur = cur["x"]
        data["elements"][0]["content"] = {"facts": [], "deep": deep}
        result = evaluate(data)
        self.assertEqual((result["submission"], result["reason_codes"]), ("blocked", ["input_invalid"]))
        legacy = {"schema": "refeval-input/1", "x": deep}
        self.assertEqual(evaluate(legacy)["submission"], "blocked")

    def test_a_resolution_recorded_after_approval_cannot_be_judged_away(self):                # A-64, the own pseudo id
        from .controls_p1b1 import entry_of, resolve, second
        case = second(Case("independent"), run_id="RUN-1", seed=1).standard_approvals()      # a true duplicate (A-146: another value would stay and contradict)
        before = case.claim_items(case.claim())["evidence_set:CL1"][1]
        resolve(case, "RES-1", "retired", entry_of(case, "E2", "F2"), reason="duplicate_registration")
        after = case.claim_items(case.claim())["evidence_set:CL1"][1]
        self.assertNotEqual(before, after)
        for approval in ("AP-doc", "AP-claim"):
            case.judge(approval, "evidence_set:CL1", before, after)
        r = evaluate(case.finish())
        self.assertEqual(r["submission"], "draft_only")
        self.assertEqual({a: r["approvals"][a]["validity"] for a in ("AP-doc", "AP-claim")},
                         {"AP-doc": "impact_pending", "AP-claim": "impact_pending"})


if __name__ == "__main__":
    unittest.main()
