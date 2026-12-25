"""Tests of the fifth independent audit (A-120 .. A-130) that are not single controls: every counterexample; the property that rebinding to
another record of the same observation never changes the selection and competition reasons (A-121); the transformations that must not
lift a numeric stop (order, citation, split of records, approvals); the register status (A-128); the required unknown checks of several
claims next to other reasons (A-129); the cited primary of another split (A-130)."""
import copy
import itertools
import unittest

from refeval import evaluate, vocab
from refeval.evaluate import _finish

from . import repro_audit6 as r6
from .controls_p1b1 import EXACT, ROUND
from .fixtures import Case, base_fact

COMPARISON = set(vocab.CHECK_REASONS["competition"]) | set(vocab.CHECK_REASONS["selection"])
NUMERIC = {c for c, (_s, family, _r) in vocab.REASONS.items() if family in ("numeric", "evidence", "document")}


def codes(data, only=None):
    found = set(evaluate(data)["reason_codes"])
    return found & only if only is not None else found


class Counterexamples(unittest.TestCase):
    def test_every_counterexample_of_the_fifth_audit_is_refused_or_ready_as_expected(self):
        rows = r6.run_all()
        self.assertEqual(len(rows), 144)
        self.assertEqual([r["label"] for r in rows if r["established"]], [])
        self.assertEqual([r["label"] for r in rows if r["rejected"] or r["submission"] == "builder_error"], [])


class SameObservationWhicheverRecordIsBound(unittest.TestCase):
    """A-121: the selection and competition reasons are a property of the OBSERVATION, not of the record bound."""

    RECORDS = [("74.8", ROUND("74.8"), {}), ("75", ROUND("75"), {}), ("74.84", EXACT("74.84"), {}),
               ("74.84", ROUND("74.84"), dict(observed_counts=dict(numerator=7484, denominator=10000), n_eval=10000))]
    OTHERS = [EXACT("74.76"), EXACT("74.84"), ROUND("74.8"), ROUND("75"), EXACT("61.00")]

    def build(self, bound, partner, other, selection, setting, bind_second):
        c = Case()
        (v1, o1, x1), (v2, o2, x2) = bound, partner
        c.reset_fact(run=r6.run("G", 1, "RUN-1"), value=v1, value_object=o1, **x1)
        r6.second(c, "E2", "F2", run_id="RUN-1", seed=1, run=r6.run("G", 1, "RUN-1"), value_object=o2, **x2)
        over = {} if setting is None else dict(setting=dict(kind="value", id=setting))
        c.add("E3", "E", dict(facts=[base_fact("F3", run_id="RUN-3", seed=3, run=r6.run("H", 3, "RUN-3"), value_object=other, **over)]))
        if bind_second:
            c.bind("CL1", "E2", "F2")
        source = (v2 if bind_second else v1)
        places = 1
        extra = {} if selection == "none" else dict(selection=selection)
        r6.say(c, "74.8", places, source=source, **extra)
        return c.standard_approvals().finish()

    def test_rebinding_inside_one_observation(self):
        checked = 0
        for a, b in itertools.permutations(self.RECORDS, 2):
            for other in self.OTHERS:
                for selection in ("none", "preselected_run"):
                    for setting in (None, "other-setting"):
                        first = codes(self.build(a, b, other, selection, setting, False), COMPARISON)
                        second = codes(self.build(a, b, other, selection, setting, True), COMPARISON)
                        self.assertEqual(first, second, (a[0], b[0], other, selection, setting))
                        checked += 1
        self.assertEqual(checked, 12 * 5 * 2 * 2)


class NothingLiftsANumericStop(unittest.TestCase):
    def test_order_citation_split_and_approvals(self):
        for mode in r6.MODES:
            base = codes(r6.cited(mode, "74.9", "74.8"), NUMERIC)
            self.assertIn("numeric_rounding_boundary", base)
            data = r6.cited(mode, "74.9", "74.8")
            extra = copy.deepcopy(data)
            for a in list(extra["approvals"]):
                extra["approvals"].append(dict(copy.deepcopy(a), approval_id=a["approval_id"] + "-again"))
            self.assertTrue(base <= codes(extra, NUMERIC))
            data["elements"] = data["elements"][::-1]
            self.assertEqual(codes(data, NUMERIC), base)
            for n in (154, 2499):
                obj = ROUND("74.84") if n == 154 else EXACT("74.84")
                self.assertIn("numeric_fact_inconsistent", codes(r6.ratio(mode, "precision", "per_class", obj, n)))

    def test_a_lattice_and_a_point(self):
        """A-121: the hulls of 74 over 159 items (117/159 .. 118/159) contain 74.00, the lattice does not."""
        for mode in r6.MODES:
            self.assertEqual(evaluate(r6.exact_vs_lattice(mode, 159))["submission"], "draft_only")
            self.assertEqual(evaluate(r6.exact_vs_lattice(mode, 200))["submission"], "ready")


class RegisterStatus(unittest.TestCase):
    def test_a_lineage_that_contradicts_the_register_fails_the_register_check_and_a_general_lineage_defect_does_not(self):
        for mode in r6.MODES:
            r = evaluate(r6.bad_lineage(mode))
            self.assertEqual(r["claims"]["CL1"]["check_status"]["register"], "fail")
        c = Case()
        e1 = c.el("E1")
        from refeval import digest
        f1 = c.facts()[0]
        e1["lineage"] = [dict(version=e1["version"], digest=digest({"kind": "E", "content": e1["content"]}),
                              facts=[dict(fact_id="F1", fact_digest=f1.digest), dict(fact_id="F1", fact_digest=f1.digest)])]
        r = evaluate(c.standard_approvals().finish())
        self.assertIn("lineage_inconsistent", r["reason_codes"])
        self.assertEqual(r["claims"]["CL1"]["check_status"]["register"], "pass")
        self.assertEqual(evaluate(Case().standard_approvals().finish())["submission"], "ready")


class RequiredUnknownChecks(unittest.TestCase):
    def test_every_claim_keeps_its_own_reason_whatever_else_stops_the_case(self):
        claims = {cid: dict(checks=dict(selection="not_evaluated: no members")) for cid in ("CL1", "CL2")}
        other = [dict(code="approval_missing", subject=None, detail="")]
        r = _finish({}, other, claims=copy.deepcopy(claims))
        named = sorted((x["subject"] for x in r["reasons"] if x["code"] == "required_check_unknown"), key=repr)
        self.assertEqual(named, ["CL1", "CL2"])
        own = [dict(code="numeric_selection_undisclosed", subject="CL1", detail="")]
        r = _finish({}, own, claims=copy.deepcopy(claims))
        self.assertEqual(sorted((x["subject"] for x in r["reasons"] if x["code"] == "required_check_unknown"), key=repr), ["CL2"])

    def test_approvals_do_not_remove_the_explanation(self):
        for mode in r6.MODES:
            for approved in (False, True):
                r = evaluate(r6.lit_mean(mode, approved))
                self.assertIn("required_check_unknown", r["reason_codes"])
                self.assertEqual(r["claims"]["CL1"]["check_status"]["selection"], "unknown")


class CitedPrimaryOfAnotherSplit(unittest.TestCase):
    def test_both_reasons(self):
        for mode in r6.MODES:
            got = codes(r6.primary_dev(mode))
            self.assertTrue({"numeric_fact_inconsistent", "numeric_source_record_mismatch"} <= got, got)


class EarlierApprovals(unittest.TestCase):
    def test_inputs_approved_under_ref_numeric_3_do_not_meet_the_new_rules_automatically(self):
        import json
        import pathlib
        rows = json.loads((pathlib.Path(__file__).resolve().parent / "legacy4" / "frozen_ca70869.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 3)
        for row in rows:
            r = evaluate(row["input"])
            self.assertEqual(row["verdict_then"], "ready")
            self.assertNotEqual(r["submission"], "ready", row["name"])
            self.assertIn("approval_impact_pending", r["reason_codes"], row["name"])


if __name__ == "__main__":
    unittest.main()
