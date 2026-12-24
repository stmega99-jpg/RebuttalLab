"""A-107, A-108: what ready means, the fixed scope of a result and the status of every check of a claim."""
import copy
import unittest

from refeval import evaluate, vocab
from refeval import evaluate as _evaluate_module  # noqa: F401  (the function is the package attribute)

from .controls import CONTROLS
from .controls_p1b1 import NEW
from .fixtures import Case


def results():
    for name, builder, state, codes in CONTROLS:
        yield name, evaluate(builder())
    for name, kind, builder, state, codes, twin in NEW:
        yield name, evaluate(builder())


class Scope(unittest.TestCase):
    def test_the_scope_is_fixed_by_the_evaluator_and_names_what_ready_does_not_mean(self):
        r = evaluate(Case().standard_approvals().finish())
        scope = r["evaluation_scope"]
        self.assertEqual(scope["evaluator_version"], vocab.EVALUATOR_VERSION)
        self.assertEqual((scope["input_schema"], scope["result_schema"], scope["numeric_rules_version"]),
                         (vocab.SCHEMA_INPUT, vocab.SCHEMA_RESULT, vocab.NUMERIC_RULES_VERSION))
        text = " ".join(scope["out_of_scope"])
        for words in ("scientific truth", "really run", "really says", "real person", "statistical independence", "authenticity of times",
                      "cryptographic signature", "byte identity", "permission to submit", "reproducibility"):
            self.assertIn(words, text)
        self.assertIn("not the product's submission gate", scope["product_gate"])

    def test_an_input_cannot_widen_or_narrow_the_scope(self):
        data = Case().standard_approvals().finish()
        data["evaluation_scope"] = dict(out_of_scope=[], ready_means="anything")
        r = evaluate(data)
        self.assertIn("input_invalid", r["reason_codes"])
        self.assertEqual(r["evaluation_scope"], evaluate(Case().standard_approvals().finish())["evaluation_scope"])

    def test_ready_has_no_failed_and_no_unknown_check_and_every_status_is_closed(self):
        ready = 0
        for name, r in results():
            for cid, claim in r["claims"].items():
                status = claim.get("check_status", {})
                self.assertTrue(set(status.values()) <= set(vocab.CHECK_STATUSES), (name, status))
                if r["submission"] == "ready":
                    self.assertFalse({"fail", "unknown"} & set(status.values()), (name, cid, status))
                if r["submission"] == "blocked" and status:
                    pass
            if r["submission"] == "ready":
                ready += 1
        self.assertGreater(ready, 150)

    def test_not_applicable_alone_never_stops_and_a_literature_check_of_an_own_experiment_is_not_applicable(self):
        r = evaluate(Case().standard_approvals().finish())
        self.assertEqual(r["submission"], "ready")
        self.assertEqual(r["claims"]["CL1"]["check_status"]["literature"], "not_applicable")
        self.assertEqual({v for k, v in r["claims"]["CL1"]["check_status"].items() if k != "literature"}, {"pass"})

    def test_a_check_that_ran_and_found_a_contradiction_is_fail_not_evaluated(self):
        from .controls_p1b1 import conflicting, finished
        r = evaluate(finished(conflicting(Case())))
        self.assertEqual(r["claims"]["CL1"]["checks"]["competition"], "evaluated")
        self.assertEqual(r["claims"]["CL1"]["check_status"]["competition"], "fail")

    def test_an_unknown_required_check_never_gives_ready(self):
        """The safety net of _finish, on a claim record whose check did not run and no stop reason: required_check_unknown."""
        from refeval.evaluate import _finish
        r = _finish({}, [], claims={"CL1": dict(checks=dict(value="not_evaluated: something is missing"))})
        self.assertEqual(r["submission"], "draft_only")
        self.assertEqual(r["reason_codes"], ["required_check_unknown"])
        self.assertEqual(r["claims"]["CL1"]["check_status"]["value"], "unknown")

    def test_approvals_signatures_and_judgements_do_not_change_the_status_of_a_check(self):
        from .controls_p1b1 import conflicting, finished
        base = finished(conflicting(Case("independent")))
        extra = copy.deepcopy(base)
        for a in list(extra["approvals"]):
            again = dict(copy.deepcopy(a), approval_id=a["approval_id"] + "-again", approver="P-extra", level="independent")
            again["signature_id"] = "SIG-" + again["approval_id"]
            extra["approvals"].append(again)
            extra["signatures"].append(dict(signature_id=again["signature_id"], signer="P-extra", signed_digest="0" * 64, spec_version=2,
                                            verification="verified"))
            for b in a["bound"]:
                extra["impact_judgements"].append(dict(judgement_id=f"J-{again['approval_id']}-{len(extra['impact_judgements'])}",
                                                       approval_id=again["approval_id"], element_id=b["id"], from_digest=b["digest"],
                                                       to_digest="e" * 64, outcome="no_impact", judged_by="P-extra", level="independent", at=900))
        self.assertNotIn("input_invalid", evaluate(extra)["reason_codes"])
        self.assertEqual(evaluate(base)["claims"]["CL1"]["check_status"], evaluate(extra)["claims"]["CL1"]["check_status"])

    def test_non_finite_numbers_anywhere_are_refused(self):
        """A-109: the trusted boundary refuses non-finite numbers; the evaluator refuses them too wherever they reach it."""
        for value in (float("nan"), float("inf"), float("-inf")):
            data = Case().standard_approvals().finish()
            data["approvals"][0]["granted_at"] = value
            self.assertEqual(evaluate(data)["submission"], "blocked")
            data = Case().standard_approvals().finish()
            e1 = next(e for e in data["elements"] if e["id"] == "E1")
            e1["content"]["facts"][0]["n_eval"] = value
            r = evaluate(data)
            self.assertEqual(r["submission"], "blocked")
            self.assertIn("input_invalid", r["reason_codes"])

    def test_every_numeric_evidence_and_document_reason_belongs_to_one_check(self):
        mapped = [c for codes in vocab.CHECK_REASONS.values() for c in codes]
        self.assertEqual(len(mapped), len(set(mapped)))
        needed = {c for c, (_s, family, _r) in vocab.REASONS.items() if family in ("numeric", "evidence", "document")}
        self.assertEqual(needed - set(mapped), {"required_check_unknown"})


if __name__ == "__main__":
    unittest.main()
