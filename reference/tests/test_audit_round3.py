"""Regression tests for the third audit round: A-44 .. A-48 (hand-written expectations)."""
import copy
import unittest

from refeval import evaluate, history_record
from refeval.canon import authors_digest

from . import audit_cases
from .controls import combined_change, judged_claim, old_digest
from .fixtures import Case, ready_case

PEND = ("approval_impact_pending", "signature_not_applicable")
EXPECTED = {
    "A-44": [("ready", ()), ("draft_only", ("approval_withdrawn", "human_judgment_required")), ("draft_only", ("approval_impact_pending",)),
             ("draft_only", ("approval_impact_pending",)), ("draft_only", ("approval_impact_pending",))],
    "A-45": [("draft_only", ("approval_below_min_spec", "signature_not_applicable")),
             ("blocked", ("min_spec_below_trusted",) + PEND)],
    "A-46": [("draft_only", ("approval_not_independent",)), ("draft_only", PEND)],
    "A-47": [("blocked", ("version_content_conflict", "approval_invalidated", "signature_not_applicable")), ("blocked", ("version_content_conflict",))],
    "A-48": [("draft_only", ("approval_invalidated",)), ("draft_only", ("approval_invalidated",)), ("draft_only", ("approval_invalidated",))],
}


def only_entry(test, result):
    """The single entry of history_to_record, asserted before it is used."""
    test.assertEqual(len(result["history_to_record"]), 1, result["history_to_record"])
    return result["history_to_record"][0]


class ReportedCounterexamples(unittest.TestCase):
    def test_every_reported_counterexample_has_the_hand_written_result(self):
        got = audit_cases.run_all()
        for finding, steps in EXPECTED.items():
            self.assertEqual(len(got[finding]), len(steps), finding)
            for step, (state, codes) in zip(got[finding], steps):
                with self.subTest(finding=finding, step=step["step"]):
                    self.assertEqual((step["submission"], tuple(step["codes"])), (state, tuple(sorted(codes))))


class ClaimNeedsAreDerivedAndBound(unittest.TestCase):                           # A-44
    def test_the_need_is_derived_from_the_claim_not_from_a_flag_of_the_input(self):
        from refeval.science import evaluate_claim
        case = judged_claim()
        elements = {e["id"]: e for e in case.inp["elements"]}
        self.assertEqual(evaluate_claim(case.claim(), elements)[1], {"population"})
        for variant in ("flag_false", "key_removed"):
            changed = judged_claim()
            if variant == "flag_false":
                changed.claim()["attributes"]["population"]["needs_judgment"] = False
            else:
                del changed.claim()["attributes"]["population"]["needs_judgment"]
            self.assertEqual(evaluate_claim(changed.claim(), {e["id"]: e for e in changed.inp["elements"]})[1], set())
        self.assertEqual(case.claim_needs(), [("CL1", True, {"population"})])

    def test_the_document_approval_is_stale_after_any_change_of_the_requirement(self):
        for name, change in (
                ("dropped", lambda c: c.claim()["attributes"]["population"].update(needs_judgment=False)),
                ("replaced", lambda c: (c.claim()["attributes"]["population"].update(needs_judgment=False),
                                        c.claim()["attributes"]["estimand"].update(needs_judgment=True))),
                ("added", lambda c: c.claim()["attributes"]["estimand"].update(needs_judgment=True))):
            with self.subTest(change=name):
                case = judged_claim()
                change(case)
                record = evaluate(case.finish())["approvals"]["AP-doc"]
                self.assertEqual((record["validity"], record["binding"]), ("impact_pending", "pending"))

    def test_a_new_document_approval_carries_the_new_requirement(self):
        case = judged_claim()
        case.revoke("Z", "withdrawn")
        case.claim()["attributes"]["population"]["needs_judgment"] = False
        case.approve("document", "D1", "AP-doc-2", granted_at=800)
        self.assertEqual(evaluate(case.finish())["submission"], "ready")


class TrustedMinimumFormat(unittest.TestCase):                                   # A-45
    def test_the_trusted_floor_is_an_input_and_is_never_inferred(self):
        case = Case("independent")
        case.inp["rules"].update(min_spec_version=1, trusted_min_spec_version=1)
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", spec=1)
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev", spec=1)
        result = evaluate(case.finish())
        self.assertEqual((result["submission"], result["reasons"]), ("ready", []))     # nothing says the minimum was once 2

    def test_documented_range_a_complete_rollback_of_every_input_is_not_detected(self):
        """NOT a guarantee. If the trusted floor, the minimum and the approvals are all put back together, the evaluator
        has nothing to compare with: the floor must be kept by the system around it (SPEC.md section 6.5)."""
        case = Case("independent")
        case.inp["rules"].update(min_spec_version=1, trusted_min_spec_version=1)
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev", spec=2)
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="P-rev", spec=1)
        self.assertEqual(evaluate(case.finish())["submission"], "ready")

    def test_lowering_only_the_minimum_is_refused(self):
        case = Case("independent")
        case.inp["rules"]["min_spec_version"] = 1
        self.assertIn("min_spec_below_trusted", evaluate(case.standard_approvals().finish())["reason_codes"])


class AuthorSetBinding(unittest.TestCase):                                       # A-46
    def test_the_author_set_digest_ignores_order_case_and_nothing_else(self):
        base = authors_digest(["P-author", "P-second"])
        self.assertEqual(base, authors_digest(["P-second", "P-author"]))
        self.assertEqual(base, authors_digest(["p-AUTHOR", "P-SECOND"]))
        self.assertEqual(base, authors_digest(["P-author", "P-second", "p-author"]))
        self.assertNotEqual(base, authors_digest(["P-author"]))
        self.assertNotEqual(base, authors_digest(["P-author", "P-second", "P-third"]))
        self.assertNotEqual(base, authors_digest(["P-author", "P-other"]))

    def test_only_independent_approvals_carry_the_author_set(self):
        case = Case("independent")
        case.approve("document", "D1", "AP-self", level="self", signed=False)
        case.approve("document", "D1", "AP-doc", level="independent", approver="P-rev")
        self.assertNotIn("authors:CASE-A", [b["id"] for b in case.approval("AP-self")["bound"]])
        self.assertIn("authors:CASE-A", [b["id"] for b in case.approval("AP-doc")["bound"]])

    def test_the_author_set_is_the_approvals_own_and_cannot_be_judged_away(self):
        case = Case("independent")
        case.inp["authors"] = ["P-author", "P-rev"]
        case.standard_approvals()
        before = authors_digest(case.inp["authors"])
        case.inp["authors"] = ["P-author"]
        case.judge("AP-doc", "authors:CASE-A", before, authors_digest(case.inp["authors"]))
        record = evaluate(case.finish())["approvals"]["AP-doc"]
        self.assertEqual(record["validity"], "impact_pending")

    def test_the_scope_of_what_is_guaranteed_is_the_recorded_ids(self):
        """The evaluator compares recorded person ids with the recorded author set; who a person really is is outside."""
        case = Case("independent")
        case.inp["authors"] = ["P-author"]
        case.approve("document", "D1", "AP-doc", level="independent", approver="Someone-else-under-another-id")
        case.approve("claim", "CL1", "AP-claim", level="independent", approver="Someone-else-under-another-id")
        self.assertEqual(evaluate(case.finish())["submission"], "ready")


class VersionRegistry(unittest.TestCase):                                         # A-47
    def test_the_conflict_names_the_element_the_version_and_the_sources(self):
        from .controls import two_contents
        result = evaluate(two_contents(third=True).finish())
        found = [r for r in result["reasons"] if r["code"] == "version_content_conflict"]
        self.assertEqual(len(found), 1, result["reasons"])
        self.assertEqual(found[0]["subject"], "E1")
        self.assertIn("version 1 has 2 different contents (approval Claim, approval Doc)", found[0]["detail"])

    def test_a_judgement_never_resolves_it(self):
        from .controls import two_contents
        self.assertEqual(evaluate(two_contents(third=True).finish())["reason_codes"], ["version_content_conflict"])

    def test_two_approvals_of_this_case_that_disagree_about_a_removed_element_conflict_too(self):
        case = ready_case("self_confirmed")
        case.approve("document", "D1", "AP-doc-2", granted_at=800)
        for aid, digest_ in (("AP-doc", "1" * 64), ("AP-doc-2", "2" * 64)):
            case.approval(aid)["bound"].append(dict(id="Gone", version=3, digest=digest_))
        self.assertIn("version_content_conflict", evaluate(case.finish())["reason_codes"])

    def test_the_same_content_in_all_places_is_no_conflict_and_a_version_never_mentioned_is_no_conflict(self):
        result = evaluate(ready_case("independent").finish())
        self.assertEqual(result["submission"], "ready")


class HistoryRoundTrip(unittest.TestCase):                                       # A-48
    def test_the_entry_holds_exactly_the_machine_fields(self):
        entry = only_entry(self, evaluate(combined_change().finish()))
        self.assertEqual(sorted(entry), ["approval_id", "kind"])

    def test_output_to_record_to_evaluation(self):
        case = combined_change()
        first = evaluate(case.finish())
        self.assertEqual(first["approvals"]["AP-joint"]["invalidation_basis"], "current_state")
        data = case.finish()
        self.assertEqual(len(first["history_to_record"]), 1)
        for number, entry in enumerate(first["history_to_record"], 1):
            data["revocation_history"].append(history_record(entry, f"REC-{number}", "P-orchestrator", 850))
        second = evaluate(data)
        self.assertNotIn("input_invalid", second["reason_codes"])
        record = second["approvals"]["AP-joint"]
        self.assertEqual((record["validity"], record["terminated"], record["invalidation_basis"]), ("invalidated", True, "recorded"))
        self.assertEqual(second["history_to_record"], [])                       # the same request is not made again
        self.assertEqual(evaluate(data), second)

    def test_after_the_record_a_new_approval_id_brings_ready_back(self):
        case = combined_change(restore=True)
        first = evaluate(case.finish())
        self.assertEqual(first["submission"], "ready")                          # unrecorded: the documented unguaranteed range
        case = combined_change()
        data = case.finish()
        data["revocation_history"].append(history_record(only_entry(self, evaluate(data)), "REC-1", "P-orchestrator", 850))
        case.inp["revocation_history"] = data["revocation_history"]
        case.set_content("R1", {k: v for k, v in case.el("R1")["content"].items() if k != "note"})
        case.refresh_deps()
        case.approve("document", "D1", "doc2", granted_at=900)
        self.assertEqual(evaluate(case.finish())["submission"], "draft_only")
        case.approve("joint", "J1", "AP-joint-2", granted_at=950)
        self.assertEqual(evaluate(case.finish())["submission"], "ready")

    def test_the_conversion_copies_nothing_but_the_machine_part(self):
        entry = {"approval_id": "AP-joint", "kind": "invalidated_by_combined_change", "extra": "x"}
        record = history_record(entry, "R1", "me", 5)
        self.assertEqual(record, {"record_id": "R1", "approval_id": "AP-joint", "kind": "invalidated_by_combined_change", "by": "me", "at": 5})

    def test_a_record_dated_before_the_approval_or_after_the_evaluation_is_refused(self):
        case = combined_change()
        entry = only_entry(self, evaluate(case.finish()))
        for at in (100, 5000):
            with self.subTest(at=at):
                data = case.finish()
                data["revocation_history"].append(history_record(entry, "R1", "P-orchestrator", at))
                self.assertEqual(evaluate(data)["reason_codes"], ["input_invalid"])


if __name__ == "__main__":
    unittest.main()
